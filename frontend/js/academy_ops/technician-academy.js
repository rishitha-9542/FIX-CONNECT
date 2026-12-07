(function () {
  const token = sessionStorage.getItem('fixconnect_access_token') || '';

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('techAcademyAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'fc-alert fc-alert-error' : 'fc-alert fc-alert-success';
    box.style.display = 'block';
  }

  async function apiRequest(url, options = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    };
    const response = await fetch(url, { ...options, headers });
    const body = await response.json().catch(() => ({}));
    if (!response.ok || body.success === false) {
      throw new Error(body.message || `Request failed (${response.status})`);
    }
    return body.data;
  }

  async function refreshPortal() {
    try {
      const [coursesData, enrollData, toolsData] = await Promise.all([
        apiRequest('/api/academy/courses'),
        apiRequest('/api/academy/enrollments'),
        apiRequest('/api/academy/toolkits'),
      ]);
      renderCourses(coursesData.courses || []);
      renderEnrollments(enrollData.enrollments || []);
      renderToolkits(toolsData.toolkits || []);

      const summary = document.getElementById('readinessSummary');
      const locked = (toolsData.toolkits || []).filter((t) => t.status === 'LOCKED_OUT');
      if (summary) {
        summary.textContent = locked.length
          ? `LOCKOUT ALERT: ${locked.length} assigned tool(s) require lab recalibration.`
          : 'All assigned tools calibrated within validity window.';
      }
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderCourses(courses) {
    const tbody = document.getElementById('techCoursesBody');
    if (!tbody) return;
    tbody.innerHTML = courses.length
      ? courses
          .map(
            (c) => `
        <tr>
          <td>${escapeHtml(c.course_code)}</td>
          <td>${escapeHtml(c.title)}</td>
          <td>${escapeHtml(c.passing_score_pct)}%</td>
          <td><button type="button" class="fc-btn fc-btn-sm" data-enroll-course="${escapeHtml(c.id)}">Enroll</button></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="4">No active courses available.</td></tr>';
  }

  function renderEnrollments(enrollments) {
    const tbody = document.getElementById('techEnrollmentsBody');
    if (!tbody) return;
    tbody.innerHTML = enrollments.length
      ? enrollments
          .map(
            (e) => `
        <tr>
          <td>${escapeHtml(e.course_code)} - ${escapeHtml(e.course_title || '')}</td>
          <td>${e.exam_score_pct !== null ? `${escapeHtml(e.exam_score_pct)}%` : '-'}</td>
          <td><span class="fc-badge">${escapeHtml(e.status)}</span></td>
          <td>
            ${
              e.status === 'ENROLLED' || e.status === 'FAILED'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-take-exam="${escapeHtml(e.id)}">Submit Exam</button>`
                : escapeHtml(e.certificate_id || 'Awaiting Lab Signoff')
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="4">Not enrolled in any module yet.</td></tr>';
  }

  function renderToolkits(toolkits) {
    const tbody = document.getElementById('techToolkitsBody');
    if (!tbody) return;
    tbody.innerHTML = toolkits.length
      ? toolkits
          .map(
            (t) => `
        <tr>
          <td>${escapeHtml(t.asset_tag)}</td>
          <td>${escapeHtml(t.tool_type)}</td>
          <td>${escapeHtml(t.brand_model)}</td>
          <td>${escapeHtml(t.next_calibration_due || 'N/A')}</td>
          <td><span class="fc-badge">${escapeHtml(t.status)}</span></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No tools assigned yet.</td></tr>';
  }

  document.getElementById('techCoursesBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('button[data-enroll-course]');
    if (!btn) return;
    try {
      await apiRequest('/api/academy/enrollments', {
        method: 'POST',
        body: JSON.stringify({ course_id: Number(btn.dataset.enrollCourse) }),
      });
      showAlert('Enrolled successfully.');
      await refreshPortal();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('techEnrollmentsBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('button[data-take-exam]');
    if (!btn) return;
    try {
      const updated = await apiRequest(`/api/academy/enrollments/${btn.dataset.takeExam}/exam`, {
        method: 'POST',
        body: JSON.stringify({ answers: { Q1: 1, Q2: 1 }, score_pct: 90 }),
      });
      showAlert(`Exam graded: ${updated.status}`);
      await refreshPortal();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', refreshPortal);
  } else {
    refreshPortal();
  }
})();
