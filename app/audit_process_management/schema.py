from datetime import date, datetime
from typing import Union
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.generate.schema import FileType
from app.helper.hasura.schema import HasuraActionMixin
from app.utils.schema import UserRole


class AuditProcessManagementImprovementEntry(BaseModel):
    id: UUID  # 管考改善項目紀錄 id
    document_entry_type: str  # 文件類型
    document_entry_id: UUID  # 文件id
    audit_process_management_task_id: UUID  # 管考作業 id
    audit_process_management_status_id: UUID  # 管考作業狀態id
    audit_improve_reason: str | None = None  # 發生原因
    audit_execution_description: str | None = None  # 因應作為辦理情形
    audit_proof_material: str | None = None  # 佐證資料
    audit_improve_schedule_date: date | None = None  # 時程規劃日期
    self_evaluation: int | None = None  # 自評 0: 尚未完成 1: 已完成 2: 持續追蹤


class CreatingAuditProcessManagementImprovementEntry(BaseModel):
    document_entry_type: str
    document_entry_id: UUID
    audit_process_management_task_id: UUID
    audit_process_management_status_id: UUID
    audit_improve_reason: str | None = None
    audit_execution_description: str | None = None
    audit_proof_material: str | None = None
    audit_improve_schedule_date: date | None = None
    self_evaluation: int | None = None


class Phrase(BaseModel):
    name: str  # 構面名稱


class ChecklistTopic(BaseModel):
    id: UUID
    phrase: Phrase


class ChecklistItem(BaseModel):
    id: UUID
    checklist_topic: ChecklistTopic


class AuditProcessManagementImprovementEntryReview(BaseModel):
    id: UUID
    reviewer_type: str  # 分為 higher_authority, central_authority
    review_status: bool  # true: 同意 or false: 不同意
    review_note: str  # 審核備注


class GetOnsiteAuditProcessManagementImprovementEntry(BaseModel):
    id: UUID
    audit_improve_reason: str
    audit_execution_description: str
    audit_proof_material: str
    audit_improve_schedule_date: date
    self_evaluation: int
    audit_process_management_improvement_entry_reviews: list[
        AuditProcessManagementImprovementEntryReview
    ]


class AuthorityPayload(BaseModel):
    """機關資訊模型"""

    id: UUID
    audit_session_id: UUID
    email: str | None = None
    authority_name: str | None = None
    highter_name: str | None = None
    central_name: str | None = None


class CreateAuditProcessManagementTasksInput(BaseModel):
    """寄信給稽核委員的請求模型"""

    audit_date: date
    fill_date_from: date
    fill_date_to: date
    authorities: list[AuthorityPayload]


class HasuraCreateAuditProcessManagementTasksReq(HasuraActionMixin):
    input: CreateAuditProcessManagementTasksInput


class GenericResponse(BaseModel):
    """通用回傳結構"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime


class AuditProcessManagementTask(BaseModel):
    """管考作業結構"""

    id: UUID  # 管考作業id
    year: int  # 年度
    audit_date: date  # 管考日期
    fill_date_from: date  # 填寫日期起
    fill_date_to: date  # 填寫日期迄
    on_site_audit_date: date  # 稽核日期
    authority_id: UUID  # 機關 id
    authority_name: str  # 機關名稱
    highter_name: str  # 上一級機關名稱
    higher_oid: str  # 上一級機關 oid
    central_name: str  # 中央機關名稱
    central_oid: str  # 中央機關 oid
    audit_method: str  # 稽核方式
    audit_session_id: UUID  # 稽核場次 id
    authority_oid: str  # 機關名稱 oid
    security_level: str  # 資通安全責任等級
    audit_category: str  # 稽核類型
    property_name: str  # 屬性
    audit_process_management_status_id: UUID  # 管考作業狀態 id
    authority_type_name: str  # 機關屬性(資安法) - 主選項 (公務機關/特定非公務機關) -> authority.type_name
    authority_note: str | None = Field(
        default=None, description="對機關註解"
    )  # 對機關註解
    num_of_not_filled: int  # 尚未填寫的數量
    num_of_keep_trace: int  # 需要持續追蹤的數量
    num_of_filled: int  # 已填寫的數量


class CreatingAuditProcessManagementTask(BaseModel):
    """管考作業結構"""

    year: int  # 年度
    audit_date: date  # 管考日期
    fill_date_from: date  # 填寫日期起
    fill_date_to: date  # 填寫日期迄
    on_site_audit_date: date  # 稽核日期
    authority_id: UUID  # 機關 id
    authority_name: str  # 機關名稱
    highter_name: str  # 上一級機關名稱
    higher_oid: str  # 上一級機關 oid
    central_name: str  # 中央機關名稱
    central_oid: str  # 中央機關 oid
    audit_method: str  # 稽核方式
    audit_session_id: UUID  # 稽核場次 id
    authority_oid: str  # 機關名稱 oid
    security_level: str  # 資通安全責任等級
    audit_category: str  # 稽核類型
    property_name: str  # 屬性
    authority_type_name: str  # 機關屬性(資安法) - 主選項 (公務機關/特定非公務機關) -> authority.type_name


class AuditProcessManagementStatus(BaseModel):
    """管考作業狀態"""

    id: UUID  # 管考作業狀態id
    audit_session_id: UUID  # 稽核場次 id
    admin_submit_date: datetime | None = None  # 管理員送出日期
    audited_agency_submit_date: datetime | None = None  # 受稽機關送出日期
    audited_superior_agency_submit_date: datetime | None = None  # 受稽上級機關送出日期
    audited_competent_authority_submit_date: datetime | None = (
        None  # 受稽主管機關送出日期
    )
    audited_superior_agency_review_status: (
        int  # 受稽上級機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
    )
    audited_competent_authority_review_status: (
        int  # 受稽主管機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
    )
    audited_process_status: int | None = (
        None  # 稽核管考狀態: 0-填寫中 1-上級機關審核中 2-主管機關審核中 3-審核完成
    )
    audit_process_management_task_id: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class CreateAuditProcessManagementTasksResponse(GenericResponse):
    """新增管考作業複寫 data"""

    data: list[AuditProcessManagementTask] | None = None


class AuditProcessManagementTaskRecord(AuditProcessManagementTask):
    """管考作業列表一行record的結構"""

    audited_superior_agency_review_status: (
        int  # 受稽上級機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
    )
    audited_competent_authority_review_status: (
        int  # 受稽主管機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
    )
    audited_process_status: (
        int  # 稽核管考狀態: 0-填寫中 1-上級機關審核中 2-主管機關審核中 3-審核完成
    )
    admin_submit_date: datetime | None = None  # 管理員送出日期
    audited_agency_submit_date: datetime | None = None  # 受稽機關送出日期
    audited_superior_agency_submit_date: datetime | None = None  # 受稽上級機關送出日期
    audited_competent_authority_submit_date: datetime | None = (
        None  # 受稽主管機關送出日期
    )


class AuditProcessManagementTaskActionResponse(BaseModel):
    page: int  # 當前頁碼
    page_total: int  # 每頁顯示數量
    audit_process_management_tasks: list[
        AuditProcessManagementTaskRecord
    ]  # 管考作業列表


class GetAuditProcessManagementTasksResponse(GenericResponse):
    """查詢管考作業回傳結構"""

    data: AuditProcessManagementTaskActionResponse


class GetAuditProcessManagementDataInput(BaseModel):
    """取得管考作業機關填寫相關資料請求模型"""

    audit_process_management_task_id: UUID  # 包含稽核場次和機關的相關資訊
    user_role: UserRole


class HasuraGetAuditProcessManagementDataReq(HasuraActionMixin):
    input: GetAuditProcessManagementDataInput


class ScoreRecord(BaseModel):
    """評分 Record結構"""

    id: UUID
    score: int
    max_score: int
    category: str
    item: str
    phrase_name: str | None = None


class OnsiteAuditScoreDict(BaseModel):
    """實地稽核評分表分成 ot or it"""

    it_onsite_audit_scores: list[ScoreRecord]
    ot_onsite_audit_scores: list[ScoreRecord]


class Agency(BaseModel):
    """聯絡人"""

    id: UUID  # id
    name: str  # 場次聯絡人名稱
    email: str  # 場次聯絡人信箱
    user_id: UUID | None = (
        None  # 聯絡人的 id，null: 下方可自填姓名的聯絡人、 not null: 上方從 table user帶上來的主要聯絡人
    )
    type: str | None = None  # 機關類型
    phone: str | None = None  # 場次聯絡人電話


class UserAgency(BaseModel):
    """user 聯絡人"""

    id: UUID  # id
    username: str  # user 名稱
    email: str  # user 信箱
    phone_number: str | None = None  # user 電話


class UserAgencyResponse(BaseModel):
    """
    user 聯絡人回傳

    response:
    authority: list[UserAgency]  # 機關聯絡人
    higher_authority: list[UserAgency]  # 上級機關聯絡人
    central_authority: list[UserAgency]  # 主管機關聯絡人
    """

    authority: list[UserAgency]  # 機關聯絡人
    higher_authority: list[UserAgency]  # 上級機關聯絡人
    central_authority: list[UserAgency]  # 主管機關聯絡人


class AuditControlTaskStatusInfo(BaseModel):
    """管考作業 > 填寫 > 基本資訊下面的狀態區"""

    id: UUID  # 管考作業狀態id
    admin_submit_date: datetime | None = None  # 管理員送出日期
    audited_agency_submit_date: datetime | None = None  # 受稽機關送出日期
    audited_superior_agency_submit_date: datetime | None = None  # 受稽上級機關送出日期
    audited_competent_authority_submit_date: datetime | None = (
        None  # 受稽主管機關送出日期
    )
    audited_competent_authority_review_status: (
        int  # 受稽主管機關審核狀態: 0-未收到審核 1-填寫中 2-已審核 3-審核退回
    )
    audited_process_status: (
        int  # 稽核管考狀態: 0-填寫中 1-上級機關審核中 2-主管機關審核中 3-審核完成
    )
    updated_at: datetime | None = None  # 最後更新時間
    is_audited_competent_closed: bool | None = None  # 主管機關結案
    audited_competent_review_conclusion: bool | None = (
        None  # 主管機關審核結果 0: 不同意 1:同意
    )


class AuditControlTaskInfo(BaseModel):
    """管考作業 > 填寫 > 基本資訊"""

    id: UUID  # 管考作業id
    authority_name: str  # 機關名稱
    on_site_audit_date: date  # 稽核日期
    audit_category: str  # 稽核類型
    authority_id: UUID  # 機關 id
    audit_method: str  # 稽核方式
    authority_oid: str  # 機關名稱 oid
    security_level: str  # 資通安全責任等級
    property_name: str  # 屬性
    authority_type_name: str  # 機關屬性(資安法) - 主選項 (公務機關/特定非公務機關) -> authority.type_name
    highter_name: str  # 上一級機關名稱
    higher_oid: str  # 上一級機關 oid
    audit_date: date  # 管考日期
    fill_date_from: date  # 填寫日期起
    fill_date_to: date  # 填寫日期迄
    audit_process_management_status_id: UUID  # 管考狀態 id
    authority_note: str | None = Field(
        default=None, description="對機關註解"
    )  # 對機關註解
    audit_process_management_status: AuditControlTaskStatusInfo


class AuthorityAuditControlTaskInfo(BaseModel):
    """
    機關填寫 > 填寫 > 基本資訊
    上級機關審核 > 審核 > 基本資訊
    主管機關審核 > 審核 > 基本資訊
    """

    id: UUID  # 管考作業id
    on_site_audit_date: date  # 稽核日期
    audit_date: date  # 管考日期
    fill_date_from: date  # 填寫日期起
    fill_date_to: date  # 填寫日期迄
    authority_id: UUID  # 機關 id
    audit_process_management_status_id: UUID  # 管考狀態 id
    authority_note: str | None = Field(
        default=None, description="對機關註解"
    )  # 對機關註解


class ImprovementEntry(BaseModel):
    """改善項目的資料結構"""

    id: UUID | None = None  # 改善事項的 id
    document_entry_id: UUID  # 對應到的 audit_report_generator.id
    document_entry_type: (
        str  # 對應的文件類型 technical_inspection_report, onsite_audit_score_sheet,
    )
    category: str  # 分類名稱
    item: str  # 編號 + 項目名稱 + 建議
    reason: str | None = None  # 發生原因
    description: str | None = None  # 辦理情形
    audit_improve_schedule_date: date | None = None  # 時程規劃日期
    self_evaluation: int | None = None  # 自評
    audit_proof_material: str | None = None  # 佐證資料
    higher_review_id: UUID | None = None  # 上級機關審核狀態 id
    higher_review_status: bool | str | None = None  # 上級機關審核狀態（或 "-"）
    higher_review_note: str | None = None  # 上級機關備註
    central_review_id: UUID | None = None  # 主管機關審核狀態 id
    central_review_status: bool | str | None = None  # 主管機關審核狀態（或 "-"）
    central_review_note: str | None = None  # 主管機關審核備註


class AuditReportGeneratorItem(BaseModel):
    """改善事項"""

    reviewed_list: list[ImprovementEntry]
    not_reviewed_list: list[ImprovementEntry]


class GetAuditProcessManagementTaskData(BaseModel):
    """獲取管考作業 data裡面的結構"""

    audit_process_management_task_id: UUID  # 管考作業id
    audit_process_management_task: AuditControlTaskInfo  # 基本資訊
    audit_process_management_task_agencies: list[Agency]  # 管考作業聯絡人
    audit_report_generator_entry: AuditReportGeneratorItem  # 稽核發現
    onsite_audit_score_entry: OnsiteAuditScoreDict  # 稽核分數
    technical_inspection_entry: AuditReportGeneratorItem  # 技術檢測發現
    technical_inspection_audit_score_entries: list[ScoreRecord]  # 技術檢測稽核分數
    audit_process_management_status_entries: list[
        AuditProcessManagementStatus
    ]  # 管考歷程
    user_agencies: list[Agency]  # 場次機關聯絡人
    user_agencies_dropdown: UserAgencyResponse  # 場次機關聯絡人下拉選單
    technical_inspection_compliance_statuses: list[dict]  # 實地稽核法尊情形
    onsite_audit_compliance_statuses: list[dict]  # 技術檢測法尊情形


class GetAuthorityAuditProcessManagementTaskData(BaseModel):
    """獲取機關填寫 > 填寫 data裡面的結構"""

    audit_process_management_task_id: UUID  # 管考作業id
    audit_process_management_task: AuditControlTaskInfo  # 基本資訊
    audit_report_generator_entry: AuditReportGeneratorItem  # 稽核發現
    technical_inspection_entry: AuditReportGeneratorItem  # 技術檢測發現
    audit_process_management_status_entries: list[
        AuditProcessManagementStatus
    ]  # 管考歷程
    technical_inspection_compliance_statuses: list[dict]  # 實地稽核法尊情形
    onsite_audit_compliance_statuses: list[dict]  # 技術檢測法尊情形


class GetHigherAuthorityAuditProcessManagementTaskData(BaseModel):
    """獲取上級機關審核 > 審核 data裡面的結構"""

    audit_process_management_task_id: UUID  # 管考作業id
    audit_process_management_task: AuditControlTaskInfo  # 基本資訊
    audit_report_generator_entry: AuditReportGeneratorItem  # 稽核發現
    technical_inspection_entry: AuditReportGeneratorItem  # 技術檢測發現
    audit_process_management_status_entries: list[
        AuditProcessManagementStatus
    ]  # 管考歷程
    technical_inspection_compliance_statuses: list[dict]  # 實地稽核法尊情形
    onsite_audit_compliance_statuses: list[dict]  # 技術檢測法尊情形


class GetCentralAuthorityAuditProcessManagementTaskData(BaseModel):
    """獲取主管機關審核 > 審核 data裡面的結構"""

    audit_process_management_task_id: UUID  # 管考作業id
    audit_process_management_task: AuditControlTaskInfo  # 基本資訊
    audit_report_generator_entry: AuditReportGeneratorItem  # 稽核發現
    technical_inspection_entry: AuditReportGeneratorItem  # 技術檢測發現
    audit_process_management_status_entries: list[
        AuditProcessManagementStatus
    ]  # 管考歷程
    technical_inspection_compliance_statuses: list[dict]  # 實地稽核法尊情形
    onsite_audit_compliance_statuses: list[dict]  # 技術檢測法尊情形


class GetAuditProcessManagementTaskDataResponse(GenericResponse):
    """管考作業機關填寫 data"""

    data: (
        Union[
            GetAuditProcessManagementTaskData,
            GetAuthorityAuditProcessManagementTaskData,
            GetHigherAuthorityAuditProcessManagementTaskData,
            GetCentralAuthorityAuditProcessManagementTaskData,
        ]
        | None
    ) = None


class UpsertAuditProcessManagementDataInput(BaseModel):
    """更新管考作業機關填寫相關資料請求模型"""

    audit_process_management_task_id: UUID  # 包含稽核場次和機關的相關資訊
    is_completed: bool
    authority_note: str | None = None  # 對機關註解
    audit_process_management_improvement_entries: list[dict] | None = (
        None  # 稽核改善建議
    )
    audit_process_management_improvement_entry_review: list[dict] | None = (
        None  # 主管/上級/中央機關審核
    )
    audit_process_management_task_agencies: list[dict] | None = (
        None  # 管考作業-機關聯絡人
    )
    user_role: str  # 管考作業: admin, 機關填寫: authority, 上級機關審核: higher_authority, 主管機關審核: central_authority


class HasuraUpsertAuditProcessManagementDataReq(HasuraActionMixin):
    input: UpsertAuditProcessManagementDataInput


class UpsertAuditProcessManagementListData(BaseModel):
    """更新管考作業 機關填寫相關資料回傳模型"""

    audit_process_management_task_id: UUID  # 管考作業id
    is_completed: bool = Field(default=False, description="是否送出")
    audit_process_management_task_agencies: bool = Field(
        default=False, description="更新機關聯絡人"
    )
    audit_process_management_status: bool = Field(
        default=False, description="更新管考狀態"
    )
    audit_process_management_task: bool = Field(
        default=False, description="更新對機關註解"
    )


class UpsertAuthorityAuditProcessManagementListData(BaseModel):
    """更新機關填寫相關資料回傳模型"""

    audit_process_management_task_id: UUID  # 管考作業id
    is_completed: bool = Field(default=False, description="是否送出")
    audit_process_management_improvement_entries: bool = Field(
        default=False, description="更新機關填寫待改善事項"
    )  # 稽核分數
    audit_process_management_task: bool = Field(
        default=False, description="更新管考場次持續追蹤、完成的數量"
    )
    audit_process_management_status: bool = Field(
        default=False, description="更新管考狀態"
    )
    # mail_notify_superior_agencies: list = Field(
    #     default=[], description="寄信通知上級機關聯絡人"
    # )


class UpsertHigherAuthorityAuditProcessManagementListData(BaseModel):
    """更新管考作業 機關填寫相關資料回傳模型"""

    audit_process_management_task_id: UUID  # 管考作業id
    is_completed: bool = Field(default=False, description="是否送出")
    audit_process_management_improvement_entry_review: bool = Field(
        default=False, description="更新機關審核事項"
    )
    audit_process_management_status: bool = Field(
        default=False, description="更新管考狀態"
    )
    # mail_notify_superior_agencies: list = Field(
    #     default=[], description="寄信通知上級機關聯絡人"
    # )


class UpsertCentralAuthorityAuditProcessManagementListData(BaseModel):
    """更新管考作業 機關填寫相關資料回傳模型"""

    audit_process_management_task_id: UUID  # 管考作業id
    is_completed: bool = Field(default=False, description="是否送出")
    audit_process_management_improvement_entry_review: bool = Field(
        default=False, description="更新機關審核事項"
    )
    audit_process_management_status: bool = Field(
        default=False, description="更新管考狀態"
    )
    # mail_notify_superior_agencies: list = Field(
    #     default=[], description="寄信通知上級機關聯絡人"
    # )


class UpsertAuditProcessManagementTaskDataResponse(GenericResponse):
    """新增管考作業複寫 data"""

    data: (
        Union[
            UpsertAuditProcessManagementListData,
            UpsertAuthorityAuditProcessManagementListData,
            UpsertHigherAuthorityAuditProcessManagementListData,
            UpsertCentralAuthorityAuditProcessManagementListData,
        ]
        | None
    ) = None


class ReControlAuditProcessManagementTaskPayload(BaseModel):
    id: UUID
    audit_process_management_status_id: UUID
    audit_date: date
    fill_date_from: date
    fill_date_to: date


class ReControlAuditProcessManagementTaskInput(BaseModel):
    """再管考 action的參數"""

    audit_process_management_tasks: list[ReControlAuditProcessManagementTaskPayload]


class HasuraReControlAuditProcessManagementTasksReq(HasuraActionMixin):

    input: ReControlAuditProcessManagementTaskInput


class ReControlAuditProcessManagementTasksResponse(GenericResponse):
    """再管考回傳成功管考的陣列"""

    data: list[AuditProcessManagementTask]


class LatestAuditProcessManagementStatus(BaseModel):
    id: UUID
    audit_session_id: UUID
    admin_submit_date: date


class ReControlAuditProcessManagementImprovementEntry(BaseModel):
    id: UUID
    document_entry_type: str
    document_entry_id: UUID
    audit_process_management_task_id: UUID
    audit_process_management_status_id: UUID
    audit_improve_reason: str | None = None
    audit_execution_description: str | None = None
    audit_proof_material: str | None = None
    audit_improve_schedule_date: date | None = None
    self_evaluation: int | None = None


class AuditSession(BaseModel):
    id: UUID
    on_site_audit_date: date  # 稽核日期
    authority: AuthorityPayload


class AuditProcessManagementTaskMail(BaseModel):
    """通知管考 action 參數"""

    id: UUID


class SendToAuditControlNotificationInput(BaseModel):
    """寄信給收件者的請求模型"""

    audit_process_management_tasks: list[AuditProcessManagementTaskMail]


class HasuraSendToAuditControlNotificationsArgsReq(HasuraActionMixin):
    input: SendToAuditControlNotificationInput


class SendToAuditControlNotificationsResponse(GenericResponse):
    """
    通知收件者的信件的回傳結構
    system_msg_code
    system_msg
    timestamp
    data: SendToAuditControlNotificationInput
    """

    data: list[AuditProcessManagementTaskMail] | None = None


class GetAuditProcessManagementImprovementEntryHistoryTopicData(BaseModel):
    """待改善項目歷史紀錄的 topic那四個欄位"""

    category: str | None = None  # 分類
    item: str | None = None  # 項目
    reason: str | None = None  # 發生原因
    description: str | None = None  # 因應作為辦理情形


class GetAuditProcessManagementImprovementEntryHistoryData(BaseModel):
    """待改善項目歷史紀錄的下方歷史紀錄區塊"""

    id: UUID  # 改善項目的 id (audit_process_management_improvement_entry.id)
    document_entry_id: UUID  # 關聯到的 audit_report_generator.id
    document_entry_type: str  # 對應的文件類型
    audited_agency_submit_date: datetime | None = None  # 送審時間
    audit_improve_schedule_date: datetime | None = None  # 時程規劃日期
    audit_proof_material: str | None = None  # 佐證資料
    self_evaluation: int  # 自評 0: 尚未完成 1: 已完成 2: 持續追蹤
    higher_review_status: bool | str | None = None  # 上級機關審核狀態（或 "-"）
    higher_review_note: str | None = None  # 上級機關備註
    central_review_status: bool | str | None = None  # 主管機關審核狀態（或 "-"）
    central_review_note: str | None = None  # 主管機關備註


class GetAuditProcessManagementImprovementEntryHistoryDataResponse(BaseModel):
    """待改善項目歷史紀錄的回傳結構"""

    audit_process_management_improvement_entry_id: UUID
    topic: GetAuditProcessManagementImprovementEntryHistoryTopicData
    histories: list[GetAuditProcessManagementImprovementEntryHistoryData]


class AuditProcessManagementImprovementEntryInput(BaseModel):
    """待改善項目歷史紀錄的請求模型"""

    id: UUID  # audit_process_management_improvement_entry_id


class HasuraGetAuditProcessManagementImprovementEntryHistoryReq(HasuraActionMixin):
    input: AuditProcessManagementImprovementEntryInput


class GetAuditProcessManagementImprovementEntryHistoryResponse(GenericResponse):
    """
    通知收件者的信件的回傳結構
    system_msg_code
    system_msg
    timestamp
    data: SendToAuditControlNotificationInput
    """

    data: GetAuditProcessManagementImprovementEntryHistoryDataResponse | None = None


class CentralAuthorityContralTaskExportRequest(BaseModel):
    """Next Committee export request schema."""

    year: int | None = Field(default=None, description="年度")
    authority_name: str | None = Field(default=None, description="機關名稱")
    highter_name: str | None = Field(default=None, description="上級機關")
    central_name: str | None = Field(default=None, description="中央目的事業主管機關")
    file_type: FileType = Field(default=FileType.xlsx, description="輸出檔案格式")
    page: int | None = Field(default=1, description="頁碼")
    page_num: int | None = Field(default=1000000000, description="每頁筆數")
