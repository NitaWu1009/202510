import logging
import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from io import BytesIO
from pathlib import Path
from string import Template

from jinja2 import Template as JinjaTemplate

from app.core.config import MEDIA_DIR, MailSettings
from app.helper.utlis import get_current_year, is_valid_email

BASE_TEMPLATE_PATH = Path("app/templates/email/common_template.html")
logger = logging.getLogger(__name__)

# Email configuration - load from environment variables
settings = MailSettings()
EMAIL_HOST = settings.EMAIL_HOST
EMAIL_PORT = settings.EMAIL_PORT
EMAIL_USER = settings.EMAIL_USER
EMAIL_PASSWORD = settings.EMAIL_PASSWORD
EMAIL_USE_TLS = settings.EMAIL_USE_TLS
TEMPLATE_DIR = Path(settings.EMAIL_TEMPLATES_DIR)


def get_template(template_name):
    """
    Load an email template from the template directory.

    Args:
        template_name: Name of the template file (without extension)

    Returns:
        Template object containing the email template
    """
    template_path = TEMPLATE_DIR / f"{template_name}.html"
    try:
        with open(template_path, "r", encoding="utf-8") as template_file:
            template_content = template_file.read()
        return Template(template_content)
    except FileNotFoundError:
        logger.error(f"Email template {template_name} not found at {template_path}")
        raise ValueError(f"Email template {template_name} not found")


def render_email_content(
    subject,
    db_content,
    template_params=None,
    with_layout: bool = True,
) -> str:
    """
    預先渲染 email db_content（包含驗證碼、過期日、base layout）

    Returns: 渲染完畢的 html string
    """
    """完整渲染 email 內容，可選擇是否含 layout"""
    inner = render_inner_html(db_content, template_params)
    return wrap_layout(subject, inner) if with_layout else inner


def render_inner_html(db_content: str, template_params: dict | None = None) -> str:
    """渲染內部 email HTML 內容（不含外框）"""
    # 檢查是否要帶驗證碼資訊
    extra_section_list = []

    if "access_code" in (template_params or {}):
        extra_section_list.append(
            "<p>您的存取碼為：<strong>{{ access_code }}</strong></p>"
        )
    if "expired_date" in (template_params or {}):
        extra_section_list.append(
            "<p>此存取碼將在 {{ expired_date }} 過期，請儘速完成確認。</p>"
        )
    extra_section = "".join(extra_section_list)
    full_content = db_content + extra_section
    full_content = full_content.replace("\\n", "\n").replace("\n", "<br>")

    # 渲染內部內容
    inner = JinjaTemplate(full_content)
    return inner.render(**(template_params or {}))


def wrap_layout(subject: str, rendered_inner: str) -> str:
    """將渲染好的 email 內容包入 base layout"""
    layout_template = JinjaTemplate(BASE_TEMPLATE_PATH.read_text(encoding="utf-8"))
    return layout_template.render(
        subject=subject,
        content=rendered_inner,
        year=get_current_year(),
    )


def replace_subject(subject: str, subject_params: dict) -> str:
    """取代 subject的變數"""
    subject = subject.replace("{{ ", "${").replace(" }}", "}")
    template = Template(subject)
    return template.substitute(**(subject_params) or {})


async def send_email(
    recipient,
    subject,
    template_name=None,
    template_params=None,
    subject_params=None,
    html_content=None,
    db_content=None,
    frontend_content=None,
    attachment_paths: list[Path] = None,
    attachment_bytes_io: list[tuple[BytesIO, str]] = None,  # 新增的 BytesIO 附件
) -> bool:
    """
    Send an email using either a template or raw HTML content.

    Args:
        recipients: List of email addresses or single email address
        subject: Email subject line
        template_name: Name of the template file to use (without extension)
        template_params: Dictionary of parameters to substitute in the template
        html_content: Raw HTML content to use instead of a template

    Returns:
        Boolean indicating success or failure
    """
    # TODO remove recipient rewrite
    if recipient and recipient.startswith("corn@ap-mic"):
        recipient = "mukicorn@gmail.com"
    if recipient == "frank@ap-mic.com":
        recipient = "mukifrank0000@gmail.com"
    # TODO remove end
    if not recipient:
        logger.error("No recipients provided for email")
        return False
    # Verify email format
    recipient = recipient.strip()
    if not is_valid_email(recipient):
        logger.error(f"Invalid email format: {recipient}")
        return False

    # 如果主旨有需要替代變數
    if subject_params:
        subject = replace_subject(subject=subject, subject_params=subject_params)
    # Prepare message content
    if template_name:
        try:
            template = get_template(template_name)
            content = template.substitute(**(template_params or {}))
        except Exception as e:
            logger.error(f"Failed to process email template: {e}")
            return False
    elif html_content:
        content = html_content
    elif db_content:
        try:
            # 渲染成 html str
            content = render_email_content(
                subject=subject,
                db_content=db_content,
                template_params=template_params,
            )
        except Exception as e:
            logger.error(f"Failed to render full_content: {e}")
            return False
    elif frontend_content:
        frontend_content = frontend_content.replace("\n", "<br>")
        # 渲染內部內容
        inner = JinjaTemplate(frontend_content)
        rendered_inner = inner.render(**(template_params or {}))

        # 套入外框
        base = JinjaTemplate(BASE_TEMPLATE_PATH.read_text(encoding="utf-8"))
        content = base.render(
            subject=subject,
            content=rendered_inner,
            year=get_current_year(),
        )
    else:
        logger.error("Either template_name or html_content must be provided")
        return False

    # Create message
    msg = MIMEMultipart("alternative")
    msg["From"] = EMAIL_USER
    msg["To"] = recipient
    msg["Subject"] = subject

    msg.attach(MIMEText(content, "html"))

    # Attach files if provided
    if attachment_paths:
        for filepath in attachment_paths:
            print(f"{filepath=}")
            try:
                path = MEDIA_DIR / filepath
                print(f"{path=}")
                if not path.exists():
                    logger.warning(f"Attachment not found: {path}")
                    continue
                with open(path, "rb") as f:
                    part = MIMEApplication(f.read(), Name=path.name)
                part["Content-Disposition"] = f'attachment; filename="{path.name}"'
                msg.attach(part)
            except Exception as e:
                logger.warning(f"Failed to attach file {filepath}: {e}")
                return False

    # Attach files from BytesIO if provided
    if attachment_bytes_io:
        for bytes_io_obj, filename in attachment_bytes_io:
            try:
                # 獲取 BytesIO 物件的內容
                file_content = bytes_io_obj.getvalue()
                part = MIMEApplication(file_content, Name=filename)
                part["Content-Disposition"] = f'attachment; filename="{filename}"'
                msg.attach(part)
                logger.info(f"Attached file from BytesIO: {filename}")
            except Exception as e:
                logger.warning(f"Failed to attach BytesIO file {filename}: {e}")
                continue  # 如果一個附件失敗，嘗試下一個

    # Send email
    try:
        if EMAIL_USE_TLS:
            with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
                if EMAIL_USER and EMAIL_PASSWORD:
                    server.login(EMAIL_USER, EMAIL_PASSWORD)
                server.starttls()
                server.send_message(msg)
                logger.info(f"send mail succ: {recipient}")
                return True
        else:
            logger.error("TLS is required for sending emails securely.")
            return False

    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False
