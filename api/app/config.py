"""运行时配置（读取 .env）"""
import os
from dotenv import load_dotenv

load_dotenv()


def _list_env(key: str, default: str = "") -> list[str]:
    v = os.getenv(key, default)
    return [s.strip() for s in v.split(",") if s.strip()] if v else []


class Settings:
    # 数据库
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./tp_couture.db")

    # JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-insecure-secret-change-me")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))

    # 初始管理员
    ADMIN_USERNAME: str = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "tpadmin123")

    # 静态资源 / 上传
    STATIC_ROOT: str = os.getenv("STATIC_ROOT", "static")
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "static/uploads")
    REFERENCE_DIR: str = os.getenv("REFERENCE_DIR", "static/references")
    STATIC_URL: str = os.getenv("STATIC_URL", "/static")

    # CORS
    CORS_ORIGINS: list[str] = _list_env("CORS_ORIGINS", "*")

    # 验证码
    CAPTCHA_EXPIRE_SECONDS: int = int(os.getenv("CAPTCHA_EXPIRE_SECONDS", "300"))

    # 邮件
    MAIL_ENABLED: bool = os.getenv("MAIL_ENABLED", "false").lower() == "true"
    MAIL_HOST: str = os.getenv("MAIL_HOST", "")
    MAIL_PORT: int = int(os.getenv("MAIL_PORT", "465"))
    MAIL_USER: str = os.getenv("MAIL_USER", "")
    MAIL_PASSWORD: str = os.getenv("MAIL_PASSWORD", "")
    MAIL_FROM: str = os.getenv("MAIL_FROM", "no-reply@tp-couture.com")
    MAIL_TO: str = os.getenv("MAIL_TO", "admin@tp-couture.com")

    # 建表
    AUTO_CREATE_TABLES: bool = os.getenv("AUTO_CREATE_TABLES", "true").lower() == "true"


settings = Settings()
