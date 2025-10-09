from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field

from app.helper.hasura.schema import HasuraActionMixin


class AuthorityProfileAgencyFillInForm(BaseModel):
    """機關基本資料調查表機關填寫表模型"""

    authority_name: str | None = None
    information_security_maintenance_vendors: str | None = None
    primary_contact_name: str | None = None
    primary_contact_phone: str | None = None
    primary_contact_email: str | None = None
    secondary_contact_name: str | None = None
    secondary_contact_phone: str | None = None
    secondary_contact_email: str | None = None
    order_num: int


class AuthorityProfileAgencyIpv4Form(BaseModel):
    """機關基本資料調查表機關 IPv4 填寫表模型"""

    ip_start: str | None = None
    ip_end: str | None = None
    order_num: int


class AuthorityProfileAgencyIpv6Form(BaseModel):
    """機關基本資料調查表機關 IPv6 填寫表模型"""

    ip_start: str | None = None
    ip_end: str | None = None
    order_num: int


class AuthorityProfile(BaseModel):
    """機關基本資料調查表模型"""

    id: UUID
    title: str = Field(
        default="機關基本資料調查表",
        description="機關基本資料調查表標題",
    )
    authority_profile_agency_fill_in: list[AuthorityProfileAgencyFillInForm] | None = (
        None
    )
    authority_profile_agency_ipv4: list[AuthorityProfileAgencyIpv4Form] | None = None
    authority_profile_agency_ipv6: list[AuthorityProfileAgencyIpv6Form] | None = None


class AuthoritySystemInventory(BaseModel):
    """機關系統清單表模型"""

    affiliated_agency: str | None = None
    affiliated_unit: str | None = None
    external_ip_address_system_device: str | None = None
    ict_system_classification: int | None = None
    system_vendor: str | None = None
    system_or_device_name: str | None = None
    system_url: str | None = None
    order_num: int | None = None


class AuthorityExcludedSystemInventoryForm(BaseModel):
    """機關排除系統清單表模型"""

    affiliated_agency: str | None = None
    affiliated_unit: str | None = None
    external_ip_address_system_device: str | None = None
    ict_system_classification: int | None = None
    system_vendor: str | None = None
    system_or_device_name: str | None = None
    system_url: str | None = None
    excluded_reason: str | None = None
    order_num: int


class TelecomCarrier(str, Enum):
    """電信業者枚舉"""

    chung_hwa = "中華電信"
    far_eastone = "遠傳電信"
    taiwan_star = "台灣之星"
    taiwan_mobile = "台灣大哥大"


class MobileOS(str, Enum):
    """行動作業系統枚舉"""

    ios = "iOS"
    android = "Android"


class ChiefContactPersonForm(BaseModel):
    """機關主管聯絡人表模型"""

    contact_type: str | None = None
    unit: str | None = None
    email: str | None = None
    phone: str | None = None
    telecom_carrier: TelecomCarrier | None = None
    mobile_os: MobileOS | None = None
    order_num: int


class ChiefContactSurveyForm(BaseModel):
    """電子郵件帳號及正副首長手機門號清冊模型"""

    authority_name: str | None = None
    editor: str | None = None
    editor_contact_phone: str | None = None
    secondary_contact_name: str | None = None
    secondary_contact_phone: str | None = None
    mail_server: str | None = None
    chief_contact_person: list[ChiefContactPersonForm] | None = None


class SocialEngineeringExcludedIPList(BaseModel):
    """社交工程演練預先排除IP列表模型"""

    ip: str | None = None
    note: str | None = None
    order_num: int


class SocialEngineeringExcludedPublicIPForm(BaseModel):
    """社交工程演練預先排除Public IP列表模型"""

    authority_name: str | None = None
    editor: str | None = None
    editor_contact_phone: str | None = None
    secondary_contact_name: str | None = None
    secondary_contact_phone: str | None = None
    social_engineering_excluded_ip_list: (
        list[SocialEngineeringExcludedIPList] | None
    ) = None


class PostEditCyberAttackDefenseExerciseInput(BaseModel):
    """編輯網路攻擊防禦演練管理請求輸入模型"""

    id: UUID
    authority_profile: AuthorityProfile | None = None
    authority_system_inventory: list[AuthoritySystemInventory] | None = None
    authority_excluded_system_inventory: (
        list[AuthorityExcludedSystemInventoryForm] | None
    ) = None
    chief_contact_survey: ChiefContactSurveyForm | None = None
    social_engineering_excluded_public_ip: (
        SocialEngineeringExcludedPublicIPForm | None
    ) = None
    is_saved: bool


class GetCyberAttackDefenseExerciseInput(BaseModel):
    """取得網路攻擊防禦演練管理請求模型"""

    id: UUID


class HasuraGetCyberAttackDefenseExerciseInput(HasuraActionMixin):
    """取得網路攻擊防禦演練管理請求模型"""

    input: GetCyberAttackDefenseExerciseInput


class GetCyberAttackDefenseExerciseDataResponse(BaseModel):
    """取得網路攻擊防禦演練管理回應模型"""

    id: UUID
    authority_profile: AuthorityProfile | None = None
    authority_system_inventory: list[AuthoritySystemInventory] | None = None
    authority_excluded_system_inventory: (
        list[AuthorityExcludedSystemInventoryForm] | None
    ) = None
    chief_contact_survey: ChiefContactSurveyForm | None = None
    social_engineering_excluded_public_ip: (
        SocialEngineeringExcludedPublicIPForm | None
    ) = None


class HasuraEditCyberAttackDefenseExerciseInput(HasuraActionMixin):
    """編輯網路攻擊防禦演練管理請求模型"""

    input: PostEditCyberAttackDefenseExerciseInput


class EditCyberAttackDefenseExerciseResponse(BaseModel):
    """編輯網路攻擊防禦演練管理回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)


class GetCyberAttackDefenseExerciseResponse(BaseModel):
    """取得網路攻擊防禦演練管理回應模型"""

    system_msg_code: int
    system_msg: str
    timestamp: datetime = Field(default_factory=datetime.now)
    data: GetCyberAttackDefenseExerciseDataResponse | None = None
