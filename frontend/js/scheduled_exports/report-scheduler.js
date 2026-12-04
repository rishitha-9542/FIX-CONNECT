(function () {
  const token =
    typeof sessionStorage !== 'undefined'
      ? sessionStorage.getItem('fixconnect_access_token') || ''
      : '';

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('expAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'exp-alert exp-alert-err' : 'exp-alert exp-alert-ok';
    box.style.display = 'block';
  }

  async function apiRequest(url, options = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    };
    const response = await fetch(url, {
      ...options,
      headers,
      credentials: 'include',
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || payload.success === false) {
      throw new Error(payload.message || `Request failed (${response.status})`);
    }
    return payload.data;
  }

  function statusBadge(status) {
    const norm = String(status || '').toUpperCase();
    if (norm === 'READY' || norm === 'ACTIVE') {
      return `<span class="exp-badge exp-badge-ready">${escapeHtml(norm)}</span>`;
    }
    if (norm === 'QUEUED') {
      return `<span class="exp-badge exp-badge-queued">${escapeHtml(norm)}</span>`;
    }
    if (norm === 'EXPIRED' || norm === 'FAILED') {
      return `<span class="exp-badge exp-badge-expired">${escapeHtml(norm)}</span>`;
    }
    return `<span class="exp-badge exp-badge-muted">${escapeHtml(norm)}</span>`;
  }

  function parseJsonInput(raw, label) {
    const text = String(raw || '').trim();
    if (!text) return {};
    try {
      const parsed = JSON.parse(text);
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
        throw new Error(`${label} must be a JSON object.`);
      }
      return parsed;
    } catch (err) {
      throw new Error(`${label}: ${err.message}`);
    }
  }

  async function loadOverview() {
    const overview = await apiRequest('/api/scheduled-exports/overview');
    document.getElementById('kpiTotalFilters').textContent = String(overview.total_filters ?? 0);
    document.getElementById('kpiActiveSchedules').textContent = String(overview.active_schedules ?? 0);
    document.getElementById('kpiTotalJobs').textContent = String(overview.total_jobs ?? 0);
    document.getElementById('kpiReadyJobs').textContent = String(overview.ready_jobs ?? 0);
    document.getElementById('kpiRowsExported').textContent = String(overview.total_rows_exported ?? 0);
  }

  async function loadFilters() {
    const data = await apiRequest('/api/scheduled-exports/filters');
    const filters = data.filters || [];
    renderFiltersTable(filters);
    populateFilterSelect(filters);
  }

  function renderFiltersTable(filters) {
    const tbody = document.getElementById('filtersTableBody');
    if (!tbody) return;
    if (!filters.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="exp-muted">No saved filters configured yet.</td></tr>';
      return;
    }
    tbody.innerHTML = filters
      .map(
        (f) => `
      <tr>
        <td>
          <strong>${escapeHtml(f.filter_code)}</strong>
          <div class="exp-muted">${escapeHtml(f.name)}</div>
        </td>
        <td><code>${escapeHtml(f.dataset_key)}</code></td>
        <td><code>${escapeHtml(JSON.stringify(f.filter_params || {}))}</code></td>
        <td>${statusBadge(f.active ? 'ACTIVE' : 'INACTIVE')}</td>
        <td>
          <button type="button" class="exp-btn exp-btn-sm exp-btn-success" data-run-filter-id="${escapeHtml(f.id)}">Run</button>
          <button type="button" class="exp-btn exp-btn-sm" data-toggle-filter-id="${escapeHtml(f.id)}" data-next-active="${f.active ? 'false' : 'true'}">${f.active ? 'Pause' : 'Enable'}</button>
        </td>
      </tr>`
      )
      .join('');
  }

  function populateFilterSelect(filters) {
    const sel = document.getElementById('schFilterId');
    if (!sel) return;
    const currentVal = sel.value;
    const activeFilters = filters.filter((f) => f.active);
    const optionsHtml = ['<option value="">-- Select Saved Filter --</option>']
      .concat(
        activeFilters.map(
          (f) => `<option value="${escapeHtml(f.id)}">${escapeHtml(f.filter_code)} (${escapeHtml(f.dataset_key)})</option>`
        )
      )
      .join('');
    sel.innerHTML = optionsHtml;
    if (currentVal) {
      sel.value = currentVal;
    }
  }

  async function loadSchedules() {
    const data = await apiRequest('/api/scheduled-exports/schedules');
    renderSchedulesTable(data.schedules || []);
  }

  function renderSchedulesTable(schedules) {
    const tbody = document.getElementById('schedulesTableBody');
    if (!tbody) return;
    if (!schedules.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="exp-muted">No scheduled briefing jobs created yet.</td></tr>';
      return;
    }
    tbody.innerHTML = schedules
      .map(
        (s) => `
      <tr>
        <td>
          <strong>${escapeHtml(s.schedule_ref)}</strong>
          <div class="exp-muted">${escapeHtml(s.name)}</div>
          <div class="exp-muted">Filter: ${escapeHtml(s.filter_code || s.filter_id)} &rarr; ${escapeHtml((s.recipients || []).join(', '))}</div>
        </td>
        <td>
          <div><code>${escapeHtml(s.cadence)}</code></div>
          <div class="exp-muted">${escapeHtml(s.output_format)}</div>
        </td>
        <td>
          <div>${escapeHtml(s.next_run_at || '-')}</div>
          ${s.last_run_at ? `<div class="exp-muted">Last: ${escapeHtml(s.last_run_at)}</div>` : ''}
        </td>
        <td>${statusBadge(s.active ? 'ACTIVE' : 'PAUSED')}</td>
        <td>
          <button type="button" class="exp-btn exp-btn-sm exp-btn-success" data-run-schedule-id="${escapeHtml(s.id)}">Run Now</button>
          <button type="button" class="exp-btn exp-btn-sm" data-toggle-schedule-id="${escapeHtml(s.id)}" data-next-active="${s.active ? 'false' : 'true'}">${s.active ? 'Pause' : 'Resume'}</button>
        </td>
      </tr>`
      )
      .join('');
  }

  async function loadHistory() {
    const ds = document.getElementById('historyFilterDataset')?.value || '';
    const st = document.getElementById('historyFilterStatus')?.value || '';
    const params = new URLSearchParams({ limit: '50' });
    if (ds) params.set('dataset_key', ds);
    if (st) params.set('status', st);
    const data = await apiRequest(`/api/scheduled-exports/jobs/history?${params.toString()}`);
    renderHistoryTable(data.jobs || []);
  }

  function renderHistoryTable(jobs) {
    const tbody = document.getElementById('historyTableBody');
    if (!tbody) return;
    if (!jobs.length) {
      tbody.innerHTML = '<tr><td colspan="8" class="exp-muted">No export jobs recorded yet.</td></tr>';
      return;
    }
    tbody.innerHTML = jobs
      .map((j) => {
        const shaShort = j.content_sha256 ? `${String(j.content_sha256).slice(0, 12)}...` : '-';
        const canDownload = j.status === 'READY' && j.signed_token && !j.is_token_expired;
        return `
      <tr>
        <td><code>${escapeHtml(j.job_ref)}</code></td>
        <td>${escapeHtml(j.dataset_key)}</td>
        <td>${escapeHtml(j.output_format)}</td>
        <td>${escapeHtml(j.row_count)} rows <div class="exp-muted">${escapeHtml(j.file_size_bytes)} B</div></td>
        <td><code title="${escapeHtml(j.content_sha256 || '')}">${escapeHtml(shaShort)}</code></td>
        <td>${escapeHtml(j.token_expires_at || '-')}</td>
        <td>${statusBadge(j.is_token_expired && j.status === 'READY' ? 'EXPIRED' : j.status)}</td>
        <td>
          <button type="button" class="exp-btn exp-btn-sm" data-preview-job-id="${escapeHtml(j.id)}">Preview</button>
          ${
            canDownload
              ? `<button type="button" class="exp-btn exp-btn-sm exp-btn-primary" data-download-job-id="${escapeHtml(j.id)}" data-download-token="${escapeHtml(j.signed_token)}">Download</button>`
              : ''
          }
        </td>
      </tr>`;
      })
      .join('');
  }

  async function previewJob(jobId) {
    const detail = await apiRequest(`/api/scheduled-exports/jobs/${jobId}?include_content=true`);
    const box = document.getElementById('artifactPreviewBox');
    if (!box) return;
    const header = [
      `Job: ${detail.job_ref} | Dataset: ${detail.dataset_key} | Format: ${detail.output_format}`,
      `Rows: ${detail.row_count} | Size: ${detail.file_size_bytes} bytes | SHA-256: ${detail.content_sha256 || ''}`,
      '------------------------------------------------------------------------',
      detail.content_body || '(Empty artifact)',
    ].join('\n');
    box.textContent = header;
    box.style.display = 'block';
  }

  async function downloadArtifact(jobId, signedToken) {
    const url = `/api/scheduled-exports/jobs/${jobId}/download?token=${encodeURIComponent(signedToken)}`;
    const response = await fetch(url, {
      method: 'GET',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      credentials: 'include',
    });
    if (!response.ok) {
      const errPayload = await response.json().catch(() => ({}));
      throw new Error(errPayload.message || `Download failed (${response.status})`);
    }
    const blob = await response.blob();
    const disp = response.headers.get('Content-Disposition') || '';
    const match = /filename="([^"]+)"/.exec(disp);
    const filename = match ? match[1] : `export_${jobId}.dat`;

    const blobUrl = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = blobUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(blobUrl);
    showAlert(`Downloaded verified artifact ${filename}.`);
  }

  async function refreshAll() {
    try {
      await Promise.all([loadOverview(), loadFilters(), loadSchedules(), loadHistory()]);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function bindEvents() {
    document.getElementById('btnRefreshAll')?.addEventListener('click', refreshAll);

    document.getElementById('btnRunDueSchedules')?.addEventListener('click', async () => {
      try {
        const res = await apiRequest('/api/scheduled-exports/schedules/run-due', { method: 'POST' });
        showAlert(`Executed ${res.executed_count} due briefing schedule(s).`);
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('historyFilterDataset')?.addEventListener('change', () => {
      loadHistory().catch((e) => showAlert(e.message, true));
    });
    document.getElementById('historyFilterStatus')?.addEventListener('change', () => {
      loadHistory().catch((e) => showAlert(e.message, true));
    });

    document.getElementById('createFilterForm')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      try {
        const extra = parseJsonInput(document.getElementById('fltParamsJson').value, 'Filter Params JSON');
        const startDate = document.getElementById('fltStartDate').value;
        const endDate = document.getElementById('fltEndDate').value;
        if (startDate) extra.start_date = startDate;
        if (endDate) extra.end_date = endDate;

        const created = await apiRequest('/api/scheduled-exports/filters', {
          method: 'POST',
          body: JSON.stringify({
            filter_code: document.getElementById('fltCode').value,
            name: document.getElementById('fltName').value,
            dataset_key: document.getElementById('fltDataset').value,
            filter_params: extra,
          }),
        });
        showAlert(`Saved filter ${created.filter_code} created.`);
        ev.target.reset();
        document.getElementById('fltParamsJson').value = '{}';
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('createScheduleForm')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      try {
        const schRef = document.getElementById('schRef').value.trim();
        const created = await apiRequest('/api/scheduled-exports/schedules', {
          method: 'POST',
          body: JSON.stringify({
            ...(schRef ? { schedule_ref: schRef } : {}),
            name: document.getElementById('schName').value,
            filter_id: Number(document.getElementById('schFilterId').value),
            cadence: document.getElementById('schCadence').value,
            output_format: document.getElementById('schFormat').value,
            recipients: document.getElementById('schRecipients').value,
          }),
        });
        showAlert(`Briefing schedule ${created.schedule_ref} created.`);
        ev.target.reset();
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('runAdhocForm')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      try {
        const filter_params = parseJsonInput(document.getElementById('adhocParamsJson').value, 'Ad-Hoc Filter Params');
        const artifact = await apiRequest('/api/scheduled-exports/jobs/run', {
          method: 'POST',
          body: JSON.stringify({
            dataset_key: document.getElementById('adhocDataset').value,
            output_format: document.getElementById('adhocFormat').value,
            ttl_minutes: Number(document.getElementById('adhocTtl').value || 60),
            filter_params,
          }),
        });
        showAlert(`Export ${artifact.job_ref} ready (${artifact.row_count} rows).`);
        await refreshAll();
        await previewJob(artifact.id);
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('filtersTableBody')?.addEventListener('click', async (ev) => {
      const target = ev.target;
      if (!(target instanceof HTMLElement)) return;
      const runId = target.getAttribute('data-run-filter-id');
      const toggleId = target.getAttribute('data-toggle-filter-id');
      try {
        if (runId) {
          const artifact = await apiRequest('/api/scheduled-exports/jobs/run', {
            method: 'POST',
            body: JSON.stringify({ filter_id: Number(runId), output_format: 'CSV' }),
          });
          showAlert(`Export ${artifact.job_ref} ready (${artifact.row_count} rows).`);
          await refreshAll();
          await previewJob(artifact.id);
        } else if (toggleId) {
          const nextActive = target.getAttribute('data-next-active') === 'true';
          await apiRequest(`/api/scheduled-exports/filters/${Number(toggleId)}`, {
            method: 'PUT',
            body: JSON.stringify({ active: nextActive }),
          });
          await refreshAll();
        }
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('schedulesTableBody')?.addEventListener('click', async (ev) => {
      const target = ev.target;
      if (!(target instanceof HTMLElement)) return;
      const runId = target.getAttribute('data-run-schedule-id');
      const toggleId = target.getAttribute('data-toggle-schedule-id');
      try {
        if (runId) {
          const artifact = await apiRequest('/api/scheduled-exports/jobs/run', {
            method: 'POST',
            body: JSON.stringify({ schedule_id: Number(runId) }),
          });
          showAlert(`Briefing ${artifact.job_ref} generated (${artifact.row_count} rows).`);
          await refreshAll();
          await previewJob(artifact.id);
        } else if (toggleId) {
          const nextActive = target.getAttribute('data-next-active') === 'true';
          await apiRequest(`/api/scheduled-exports/schedules/${Number(toggleId)}`, {
            method: 'PUT',
            body: JSON.stringify({ active: nextActive }),
          });
          await refreshAll();
        }
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('historyTableBody')?.addEventListener('click', async (ev) => {
      const target = ev.target;
      if (!(target instanceof HTMLElement)) return;
      const previewId = target.getAttribute('data-preview-job-id');
      const dlId = target.getAttribute('data-download-job-id');
      const dlToken = target.getAttribute('data-download-token');
      try {
        if (previewId) {
          await previewJob(Number(previewId));
        } else if (dlId && dlToken) {
          await downloadArtifact(Number(dlId), dlToken);
        }
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    bindEvents();
    refreshAll();
  });
})();
