"""稽核重點產製處理狀態常數

統一管理所有處理狀態，避免 magic string
"""


class ProcessingStatus:
    """處理狀態常數類別"""

    PENDING = "pending"  # 待處理 - 剛建立，等待處理
    PROCESSING = "processing"  # 處理中 - 正在執行 AI 生成
    AI_FAILED = "ai_failed"  # AI 失敗 - AI 服務呼叫失敗，需要重試
    COMPLETED = "completed"  # 完成 - 成功完成所有處理
    FAILED = "failed"  # 失敗 - 其他錯誤導致的失敗，但仍可重試
    PERMANENTLY_FAILED = "permanently_failed"  # 永久失敗 - 超過重試次數，不再重試

    @classmethod
    def get_all_status(cls):
        """取得所有狀態列表"""
        return [
            cls.PENDING,
            cls.PROCESSING,
            cls.AI_FAILED,
            cls.COMPLETED,
            cls.FAILED,
            cls.PERMANENTLY_FAILED,
        ]

    @classmethod
    def get_retry_status(cls):
        """取得需要重試的狀態列表"""
        return [cls.PENDING, cls.AI_FAILED, cls.FAILED]

    @classmethod
    def get_final_status(cls):
        """取得最終狀態列表（不需要再處理）"""
        return [cls.COMPLETED, cls.PERMANENTLY_FAILED]
