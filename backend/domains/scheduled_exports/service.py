"""
FIXCONNECT - Scheduled Exports & Briefing Service Layer
"""

from datetime import datetime, timezone
import hmac
import json
import uuid

from backend.extensions import db
from backend.domains.scheduled_exports.export_engine import (
    aggregate_dataset,
    calculate_next_run_at,
    generate_signed_download_token,
    render_export_payload,
    verify_content_checksum,
    verify_signed_download_token,
)
from backend.domains.scheduled_exports.models import (
    ARTIFACT_STATUSES,
    AsyncExportArtifact,
    CADENCES,
    DATASET_KEYS,
    OUTPUT_FORMATS,
    SavedReportFilter,
    ScheduledBriefingJob,
)
from backend.domains.scheduled_exports.validators import (
    ExportConflictError,
    ExportExpiredError,
    ExportNotFoundError,
    ExportTokenError,
    ExportValidationError,
    ScheduledExportError,
    validate_code,
    validate_enum,
    validate_filter_params,
    validate_name,
    validate_recipients,
    validate_ttl_minutes,
)

FORMAT_MIME_EXT = {
    'CSV': ('text/csv; charset=utf-8', 'csv'),
    'JSON': ('application/json; charset=utf-8', 'json'),
    'EXECUTIVE_SUMMARY': ('text/plain; charset=utf-8', 'txt'),
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ScheduledExportsService:
    """Service layer managing saved report filters, briefing schedules, export runs, and verified downloads."""

    @staticmethod
    def get_catalog_metadata() -> dict:
        return {
            'dataset_keys': list(DATASET_KEYS),
            'cadences': list(CADENCES),
            'output_formats': list(OUTPUT_FORMATS),
            'artifact_statuses': list(ARTIFACT_STATUSES),
            'filter_hints': {
                'BOOKINGS_LEDGER': ['start_date', 'end_date', 'status', 'area', 'device_category', 'limit'],
                'GST_REVENUE': ['start_date', 'end_date', 'payment_status', 'payment_method', 'payment_type', 'min_amount', 'limit'],
                'TECH_PRODUCTIVITY': ['status', 'availability', 'city', 'base_area', 'min_reliability', 'limit'],
                'PARTS_VALUATION': ['category', 'oem_only', 'low_stock_only', 'limit'],
                'WARRANTY_CLAIMS': ['start_date', 'end_date', 'status', 'covered_only', 'limit'],
            },
        }

    # ------------------------------------------------------------------
    # Saved Report Filters
    # ------------------------------------------------------------------

    @staticmethod
    def create_filter(payload: dict, actor_user_id: int | None = None) -> dict:
        if not isinstance(payload, dict):
            raise ExportValidationError("JSON object required.")

        filter_code = validate_code(payload.get('filter_code'), 'filter_code')
        if SavedReportFilter.query.filter_by(filter_code=filter_code).first():
            raise ExportConflictError(f"Saved filter '{filter_code}' already exists.")

        name = validate_name(payload.get('name'), 'name')
        dataset_key = validate_enum(payload.get('dataset_key'), DATASET_KEYS, 'dataset_key')
        raw_params = payload.get('filter_params')
        if raw_params is None and 'filter_params_json' in payload:
            raw_params = payload.get('filter_params_json')
        cleaned_params = validate_filter_params(dataset_key, raw_params)

        record = SavedReportFilter(
            filter_code=filter_code,
            name=name,
            dataset_key=dataset_key,
            filter_params_json=json.dumps(cleaned_params, sort_keys=True),
            created_by_user_id=actor_user_id,
            active=bool(payload.get('active', True)),
        )
        db.session.add(record)
        db.session.commit()
        return record.to_dict()

    @staticmethod
    def list_filters(dataset_key: str | None = None, active_only: bool = False) -> list[dict]:
        query = SavedReportFilter.query
        if dataset_key:
            norm_ds = validate_enum(dataset_key, DATASET_KEYS, 'dataset_key')
            query = query.filter_by(dataset_key=norm_ds)
        if active_only:
            query = query.filter_by(active=True)
        return [row.to_dict() for row in query.order_by(SavedReportFilter.id.desc()).all()]

    @staticmethod
    def get_filter(filter_id: int) -> dict:
        row = db.session.get(SavedReportFilter, filter_id)
        if not row:
            raise ExportNotFoundError(f"Saved report filter {filter_id} not found.")
        return row.to_dict()

    @staticmethod
    def update_filter(filter_id: int, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise ExportValidationError("JSON object required.")
        row = db.session.get(SavedReportFilter, filter_id)
        if not row:
            raise ExportNotFoundError(f"Saved report filter {filter_id} not found.")

        if 'name' in payload:
            row.name = validate_name(payload.get('name'), 'name')
        if 'active' in payload:
            row.active = bool(payload.get('active'))
        if 'filter_params' in payload or 'filter_params_json' in payload:
            raw_params = payload.get('filter_params') if 'filter_params' in payload else payload.get('filter_params_json')
            cleaned = validate_filter_params(row.dataset_key, raw_params)
            row.filter_params_json = json.dumps(cleaned, sort_keys=True)

        db.session.commit()
        return row.to_dict()

    # ------------------------------------------------------------------
    # Scheduled Briefing Jobs
    # ------------------------------------------------------------------

    @staticmethod
    def create_schedule(payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise ExportValidationError("JSON object required.")

        raw_ref = payload.get('schedule_ref')
        if raw_ref:
            schedule_ref = validate_code(raw_ref, 'schedule_ref')
        else:
            schedule_ref = f"SCH-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        if ScheduledBriefingJob.query.filter_by(schedule_ref=schedule_ref).first():
            raise ExportConflictError(f"Schedule '{schedule_ref}' already exists.")

        name = validate_name(payload.get('name'), 'name')
        filter_id = payload.get('filter_id')
        if filter_id is None:
            raise ExportValidationError("filter_id is required.")
        try:
            filter_id_int = int(filter_id)
        except (TypeError, ValueError) as exc:
            raise ExportValidationError("filter_id must be an integer.") from exc

        report_filter = db.session.get(SavedReportFilter, filter_id_int)
        if not report_filter:
            raise ExportNotFoundError(f"Saved report filter {filter_id_int} not found.")
        if not report_filter.active:
            raise ExportValidationError("Cannot attach a schedule to an inactive saved filter.")

        cadence = validate_enum(payload.get('cadence'), CADENCES, 'cadence')
        output_format = validate_enum(payload.get('output_format'), OUTPUT_FORMATS, 'output_format', default='CSV')
        recipients = validate_recipients(payload.get('recipients'))
        now = _utcnow()
        next_run_at = calculate_next_run_at(cadence, now)

        job = ScheduledBriefingJob(
            schedule_ref=schedule_ref,
            name=name,
            filter_id=report_filter.id,
            cadence=cadence,
            output_format=output_format,
            recipients_json=json.dumps(recipients),
            next_run_at=next_run_at,
            active=bool(payload.get('active', True)),
        )
        db.session.add(job)
        db.session.commit()
        return job.to_dict()

    @staticmethod
    def list_schedules(cadence: str | None = None, active_only: bool = False) -> list[dict]:
        query = ScheduledBriefingJob.query
        if cadence:
            norm_c = validate_enum(cadence, CADENCES, 'cadence')
            query = query.filter_by(cadence=norm_c)
        if active_only:
            query = query.filter_by(active=True)
        return [row.to_dict() for row in query.order_by(ScheduledBriefingJob.id.desc()).all()]

    @staticmethod
    def update_schedule(schedule_id: int, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise ExportValidationError("JSON object required.")
        job = db.session.get(ScheduledBriefingJob, schedule_id)
        if not job:
            raise ExportNotFoundError(f"Scheduled briefing job {schedule_id} not found.")

        if 'name' in payload:
            job.name = validate_name(payload.get('name'), 'name')
        if 'active' in payload:
            job.active = bool(payload.get('active'))
        if 'output_format' in payload:
            job.output_format = validate_enum(payload.get('output_format'), OUTPUT_FORMATS, 'output_format')
        if 'recipients' in payload:
            job.recipients_json = json.dumps(validate_recipients(payload.get('recipients')))
        if 'cadence' in payload:
            new_cadence = validate_enum(payload.get('cadence'), CADENCES, 'cadence')
            job.cadence = new_cadence
            job.next_run_at = calculate_next_run_at(new_cadence, _utcnow())

        db.session.commit()
        return job.to_dict()

    # ------------------------------------------------------------------
    # Export Execution & History
    # ------------------------------------------------------------------

    @staticmethod
    def run_export_job(
        payload: dict,
        actor_user_id: int | None = None,
        secret_key: str | None = None,
    ) -> dict:
        if not isinstance(payload, dict):
            raise ExportValidationError("JSON object required.")

        schedule = None
        schedule_id = payload.get('schedule_id')
        filter_id = payload.get('filter_id')
        ttl_minutes = validate_ttl_minutes(payload.get('ttl_minutes'), default=60)

        if schedule_id is not None and schedule_id != '':
            try:
                sched_int = int(schedule_id)
            except (TypeError, ValueError) as exc:
                raise ExportValidationError("schedule_id must be an integer.") from exc
            schedule = db.session.get(ScheduledBriefingJob, sched_int)
            if not schedule:
                raise ExportNotFoundError(f"Scheduled briefing job {sched_int} not found.")
            report_filter = schedule.report_filter
            if not report_filter:
                raise ExportNotFoundError("Linked saved report filter not found.")
            dataset_key = report_filter.dataset_key
            filter_params = report_filter.get_filter_params()
            output_format = validate_enum(
                payload.get('output_format'),
                OUTPUT_FORMATS,
                'output_format',
                default=schedule.output_format,
            )
        elif filter_id is not None and filter_id != '':
            try:
                filt_int = int(filter_id)
            except (TypeError, ValueError) as exc:
                raise ExportValidationError("filter_id must be an integer.") from exc
            report_filter = db.session.get(SavedReportFilter, filt_int)
            if not report_filter:
                raise ExportNotFoundError(f"Saved report filter {filt_int} not found.")
            dataset_key = report_filter.dataset_key
            filter_params = report_filter.get_filter_params()
            output_format = validate_enum(payload.get('output_format'), OUTPUT_FORMATS, 'output_format', default='CSV')
        else:
            dataset_key = validate_enum(payload.get('dataset_key'), DATASET_KEYS, 'dataset_key')
            filter_params = validate_filter_params(dataset_key, payload.get('filter_params'))
            output_format = validate_enum(payload.get('output_format'), OUTPUT_FORMATS, 'output_format', default='CSV')

        now = _utcnow()
        job_ref = f"EXP-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        artifact = AsyncExportArtifact(
            job_ref=job_ref,
            schedule_id=schedule.id if schedule else None,
            dataset_key=dataset_key,
            output_format=output_format,
            status='QUEUED',
            requested_by_user_id=actor_user_id,
            created_at=now,
        )
        db.session.add(artifact)
        db.session.flush()

        try:
            aggregated = aggregate_dataset(dataset_key, filter_params)
            rendered = render_export_payload(
                dataset_key=dataset_key,
                output_format=output_format,
                aggregated=aggregated,
                filter_params=filter_params,
                generated_at=now,
            )
            signed_token, token_expires_at = generate_signed_download_token(
                job_ref=job_ref,
                content_sha256=rendered['content_sha256'],
                secret_key=secret_key,
                ttl_minutes=ttl_minutes,
                now=now,
            )
            artifact.row_count = rendered['row_count']
            artifact.file_size_bytes = rendered['file_size_bytes']
            artifact.content_sha256 = rendered['content_sha256']
            artifact.content_body = rendered['content_body']
            artifact.signed_token = signed_token
            artifact.token_expires_at = token_expires_at
            artifact.status = 'READY'
            artifact.completed_at = _utcnow()

            if schedule is not None:
                schedule.last_run_at = now
                schedule.next_run_at = calculate_next_run_at(schedule.cadence, now)

            db.session.commit()
        except ScheduledExportError:
            db.session.rollback()
            raise
        except Exception as exc:
            artifact.status = 'FAILED'
            artifact.completed_at = _utcnow()
            db.session.commit()
            raise ScheduledExportError(f"Export execution failed: {exc}", status_code=500) from exc

        return artifact.to_dict(include_content=bool(payload.get('include_content', False)))

    @staticmethod
    def run_due_schedules(
        actor_user_id: int | None = None,
        as_of: datetime | None = None,
        secret_key: str | None = None,
    ) -> dict:
        cutoff = as_of or _utcnow()
        due_jobs = (
            ScheduledBriefingJob.query
            .filter(ScheduledBriefingJob.active.is_(True), ScheduledBriefingJob.next_run_at <= cutoff)
            .order_by(ScheduledBriefingJob.next_run_at.asc(), ScheduledBriefingJob.id.asc())
            .all()
        )
        artifacts = [
            ScheduledExportsService.run_export_job(
                {'schedule_id': job.id},
                actor_user_id=actor_user_id,
                secret_key=secret_key,
            )
            for job in due_jobs
        ]
        return {
            'executed_count': len(artifacts),
            'as_of': cutoff.isoformat(),
            'artifacts': artifacts,
        }

    @staticmethod
    def list_job_history(
        dataset_key: str | None = None,
        status: str | None = None,
        schedule_id: int | None = None,
        limit: int = 50,
    ) -> list[dict]:
        query = AsyncExportArtifact.query
        if dataset_key:
            query = query.filter_by(dataset_key=validate_enum(dataset_key, DATASET_KEYS, 'dataset_key'))
        if status:
            query = query.filter_by(status=validate_enum(status, ARTIFACT_STATUSES, 'status'))
        if schedule_id is not None:
            query = query.filter_by(schedule_id=schedule_id)
        safe_limit = max(1, min(int(limit or 50), 200))
        rows = query.order_by(AsyncExportArtifact.id.desc()).limit(safe_limit).all()
        return [row.to_dict(include_content=False) for row in rows]

    @staticmethod
    def get_job_detail(artifact_id: int, include_content: bool = False) -> dict:
        artifact = db.session.get(AsyncExportArtifact, artifact_id)
        if not artifact:
            raise ExportNotFoundError(f"Export job {artifact_id} not found.")
        return artifact.to_dict(include_content=include_content)

    @staticmethod
    def download_artifact(
        artifact_id: int,
        token: str | None,
        secret_key: str | None = None,
        now: datetime | None = None,
    ) -> dict:
        artifact = db.session.get(AsyncExportArtifact, artifact_id)
        if not artifact:
            raise ExportNotFoundError(f"Export job {artifact_id} not found.")

        if artifact.status == 'EXPIRED':
            raise ExportExpiredError("Export artifact has expired.")
        if artifact.status != 'READY':
            raise ExportConflictError(f"Export artifact is not ready for download (status={artifact.status}).")

        ref_now = now or _utcnow()

        try:
            verify_signed_download_token(
                token=token,
                job_ref=artifact.job_ref,
                content_sha256=artifact.content_sha256,
                secret_key=secret_key,
                now=ref_now,
            )
        except ExportExpiredError:
            artifact.status = 'EXPIRED'
            db.session.commit()
            raise

        if artifact.token_expires_at is not None and ref_now > artifact.token_expires_at:
            artifact.status = 'EXPIRED'
            db.session.commit()
            raise ExportExpiredError("Download token has expired.")

        if not artifact.signed_token or not hmac.compare_digest(str(token or '').strip(), artifact.signed_token):
            raise ExportTokenError("Download token does not match the active artifact token.")

        body = artifact.content_body or ''
        if not verify_content_checksum(body, artifact.content_sha256):
            raise ScheduledExportError(
                "Export artifact integrity checksum mismatch detected.",
                status_code=409,
            )

        mimetype, ext = FORMAT_MIME_EXT.get(artifact.output_format, ('application/octet-stream', 'dat'))
        filename = f"{artifact.job_ref.lower()}_{artifact.dataset_key.lower()}.{ext}"
        return {
            'content_body': body,
            'mimetype': mimetype,
            'filename': filename,
            'content_sha256': artifact.content_sha256,
            'artifact': artifact.to_dict(include_content=False),
        }

    @staticmethod
    def get_overview_metrics() -> dict:
        filters = SavedReportFilter.query.all()
        schedules = ScheduledBriefingJob.query.all()
        artifacts = AsyncExportArtifact.query.all()

        ready_count = sum(1 for a in artifacts if a.status == 'READY')
        expired_count = sum(1 for a in artifacts if a.status == 'EXPIRED')
        failed_count = sum(1 for a in artifacts if a.status == 'FAILED')
        total_rows_exported = sum(int(a.row_count or 0) for a in artifacts if a.status in ('READY', 'EXPIRED'))

        return {
            'total_filters': len(filters),
            'active_filters': sum(1 for f in filters if f.active),
            'total_schedules': len(schedules),
            'active_schedules': sum(1 for s in schedules if s.active),
            'total_jobs': len(artifacts),
            'ready_jobs': ready_count,
            'expired_jobs': expired_count,
            'failed_jobs': failed_count,
            'total_rows_exported': total_rows_exported,
        }
