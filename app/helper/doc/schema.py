from pydantic import BaseModel


class DownloadDocSchema(BaseModel):
    """zip檔案內要下載的文件資訊"""

    fpath: str
    fname: str
