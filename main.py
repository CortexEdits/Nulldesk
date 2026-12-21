import customtkinter as ctk

import config
from core import logger


def main() -> None:
    config.ensure_dirs()
    logger.setup()
    ctk.set_appearance_mode("dark")

    from ui.app import App  # импорт после настройки темы

    App().mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.log_current("Критическая ошибка при запуске")
        logger.fatal_box(f"{config.APP_NAME} не смог запуститься.\n\n"
                         f"Подробности: {config.ERROR_LOG}")
        raise SystemExit(1)
