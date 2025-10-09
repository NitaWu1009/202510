from fastapi import APIRouter

from app.audit.router import router as audit_router
from app.audit_document.router import router as audit_document_router
from app.audit_focus_generator.router import router as audit_focus_generator_router
from app.audit_process_management.router import (
    router as audit_process_management_router,
)
from app.audit_report_generator.router import router as audit_report_generator_router
from app.audit_session_notifications.router import (
    router as audit_session_notifications_router,
)
from app.audit_sessions.router import router as audit_sessions_router
from app.audit_statistic_generator.router import (
    router as audit_statistic_generator_router,
)
from app.authorities.router import router as authorities_router
from app.checklist.router import router as checklist_router
from app.committee.router import router as committee_router
from app.cronjob.router import router as cronjob_router
from app.cyber_attack_defense_exercise.router import (
    router as cyber_attack_defense_exercise_router,
)
from app.cyber_attack_defense_exercise_management.router import (
    router as cyber_attack_defense_exercise_management_router,
)
from app.data_search.router import router as data_search_router
from app.health.router import router as health_router
from app.ict_live_exercise_appeal.router import (
    router as ict_live_exercise_appeal_router,
)
from app.ict_live_exercise_appeal_review.router import (
    router as ict_live_exercise_appeal_review_router,
)
from app.observer.router import router as observer_router
from app.onsite_audit_score.router import router as onsite_audit_score_router
from app.pre_audit_notification.router import router as pre_audit_notification_router
from app.role.role_perm_router import router as role_perm_router
from app.role.role_router import router as role_router
from app.role.user_role_router import router as user_role_router
from app.sample_file.router import router as sample_file_router
from app.second_party_audit_report.router import (
    router as second_party_audit_report_router,
)
from app.second_party_audit_report_management.router import (
    router as second_party_audit_report_management_router,
)
from app.social_engineering_exercise.router import (
    router as social_engineering_exercise_router,
)
from app.system_logs.router import router as system_logs_router
from app.technical_inspection.router import router as technical_inspection_router
from app.user.router import router as user_router

router = APIRouter()

router.include_router(health_router, tags=["health"], prefix="/health")
router.include_router(audit_router, tags=["audit"], prefix="/audit")
router.include_router(
    audit_document_router, tags=["audit_document"], prefix="/audit_document"
)
router.include_router(
    audit_session_notifications_router,
    tags=["audit_session_notifications"],
    prefix="/audit_session_notifications",
)
router.include_router(
    audit_sessions_router, tags=["audit_sessions"], prefix="/audit_sessions"
)
router.include_router(checklist_router, tags=["checklist"], prefix="/checklist")
router.include_router(
    pre_audit_notification_router,
    tags=["pre_audit_notification"],
    prefix="/pre_audit_notification",
)
router.include_router(
    audit_process_management_router,
    tags=["audit_process_management"],
    prefix="/audit_process_management",
)
router.include_router(
    audit_focus_generator_router,
    tags=["audit_focus_generator"],
    prefix="/audit_focus_generator",
)
router.include_router(
    audit_report_generator_router,
    tags=["audit_report_generator"],
    prefix="/audit_report_generator",
)
router.include_router(
    audit_statistic_generator_router,
    tags=["audit_statistic_generator"],
    prefix="/audit_statistic_generator",
)
router.include_router(authorities_router, tags=["authorities"], prefix="/authorities")
router.include_router(
    cyber_attack_defense_exercise_router,
    tags=["cyber_attack_defense_exercise"],
    prefix="/cyber_attack_defense_exercise",
)
router.include_router(
    cyber_attack_defense_exercise_management_router,
    tags=["cyber_attack_defense_exercise_management"],
    prefix="/cyber_attack_defense_exercise_management",
)
router.include_router(data_search_router, tags=["data_search"], prefix="/data_search")
router.include_router(role_router, tags=["role"], prefix="/role")
router.include_router(role_perm_router, tags=["role_perm"], prefix="/role_perm")
router.include_router(system_logs_router, tags=["system_logs"], prefix="/system_logs")
router.include_router(user_router, tags=["user"], prefix="/user")
router.include_router(cronjob_router, tags=["cronjob"], prefix="/cronjob")
router.include_router(user_role_router, tags=["user_role"], prefix="/user_role")
router.include_router(observer_router, tags=["observer"], prefix="/observer")
router.include_router(committee_router, tags=["committee"], prefix="/committee")
router.include_router(
    technical_inspection_router,
    tags=["technical_inspection"],
    prefix="/technical_inspection",
)

router.include_router(sample_file_router, tags=["sample_file"], prefix="/sample_file")
router.include_router(
    second_party_audit_report_management_router,
    tags=["second_party_audit_report_management"],
    prefix="/second_party_audit_report_management",
)
router.include_router(
    second_party_audit_report_router,
    tags=["second_party_audit_report"],
    prefix="/second_party_audit_report",
)
router.include_router(
    onsite_audit_score_router, tags=["onsite_audit_score"], prefix="/onsite_audit_score"
)
router.include_router(
    ict_live_exercise_appeal_router,
    tags=["ict_live_exercise_appeal"],
    prefix="/ict_live_exercise_appeal",
)
router.include_router(
    ict_live_exercise_appeal_review_router,
    tags=["ict_live_exercise_appeal_review"],
    prefix="/ict_live_exercise_appeal_review",
)
router.include_router(
    social_engineering_exercise_router,
    tags=["social_engineering_exercise"],
    prefix="/social_engineering_exercise",
)
