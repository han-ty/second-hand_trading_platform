-- ============================================================
-- audit_logs 表分区 DDL
-- 用途：按月分区，提升按时间范围查询效率，便于定期清理
-- 使用方式：在 MySQL 中执行本脚本
-- 维护：每月月初手动执行一次，或配合定时脚本自动创建下月分区
-- ============================================================

-- 步骤 1：将现有表转换为分区表（如果已有数据，需要先重建）
-- ⚠️ 如果 audit_logs 表已有数据，以下操作会锁表，请在维护窗口执行

-- 1.1 备份现有数据
-- CREATE TABLE audit_logs_backup AS SELECT * FROM audit_logs;

-- 1.2 删除原表（⚠️ 确认备份完成后再执行）
-- DROP TABLE audit_logs;

-- 1.3 重新创建分区表
-- 注意：下面的 CREATE TABLE 需要与 SQLAlchemy 模型定义保持一致
-- 执行前请确保字段定义与 models/audit_log.py 匹配

CREATE TABLE audit_logs (
    id              INT AUTO_INCREMENT,
    operator_id     INT          NULL,
    role_type       VARCHAR(20)  NOT NULL,
    action_type     VARCHAR(50)  NOT NULL,
    target_id       INT          NULL,
    description     VARCHAR(500) DEFAULT '',
    ip_address      VARCHAR(45)  DEFAULT '',
    user_agent      VARCHAR(256) DEFAULT '',
    request_duration FLOAT       DEFAULT 0.0,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id, created_at),
    INDEX idx_audit_action (action_type),
    INDEX idx_audit_role_action (role_type, action_type),
    INDEX idx_audit_created (created_at)
)
PARTITION BY RANGE (TO_DAYS(created_at)) (
    PARTITION p202606 VALUES LESS THAN (TO_DAYS('2026-07-01')),
    PARTITION p202607 VALUES LESS THAN (TO_DAYS('2026-08-01')),
    PARTITION p202608 VALUES LESS THAN (TO_DAYS('2026-09-01')),
    PARTITION p202609 VALUES LESS THAN (TO_DAYS('2026-10-01')),
    PARTITION p202610 VALUES LESS THAN (TO_DAYS('2026-11-01')),
    PARTITION p202611 VALUES LESS THAN (TO_DAYS('2026-12-01')),
    PARTITION p202612 VALUES LESS THAN (TO_DAYS('2027-01-01')),
    PARTITION p_future VALUES LESS THAN MAXVALUE
);


-- ============================================================
-- 分区维护命令（每月执行）
-- ============================================================

-- 2.1 添加下月分区（示例：添加 2027 年 1 月分区）
-- ALTER TABLE audit_logs
-- REORGANIZE PARTITION p_future INTO (
--     PARTITION p202701 VALUES LESS THAN (TO_DAYS('2027-02-01')),
--     PARTITION p_future VALUES LESS THAN MAXVALUE
-- );

-- 2.2 删除 90 天前的分区（示例：删除 2026 年 6 月分区）
-- ALTER TABLE audit_logs DROP PARTITION p202606;

-- 2.3 查看各分区数据量
-- SELECT
--     PARTITION_NAME AS `分区`,
--     TABLE_ROWS      AS `行数`,
--     ROUND(DATA_LENGTH / 1024 / 1024, 2) AS `数据大小(MB)`
-- FROM INFORMATION_SCHEMA.PARTITIONS
-- WHERE TABLE_NAME = 'audit_logs';


-- ============================================================
-- 自动维护脚本（Python，可配合 APScheduler 每月执行）
-- ============================================================
-- 将此函数加入 scheduler.py 中，每月 1 号凌晨执行：

/*
def maintain_audit_log_partitions():
    """
    自动维护 audit_logs 分区：
    - 创建下月分区
    - 删除 90 天前的分区
    """
    from sqlalchemy import text
    from datetime import datetime, timedelta
    from dateutil.relativedelta import relativedelta

    try:
        next_month = datetime.utcnow() + relativedelta(months=1)
        partition_name = f"p{next_month.strftime('%Y%m')}"
        partition_date = (next_month + relativedelta(months=1)).strftime('%Y-%m-01')

        # 检查分区是否已存在
        check_sql = text(
            "SELECT COUNT(*) FROM INFORMATION_SCHEMA.PARTITIONS "
            "WHERE TABLE_NAME = 'audit_logs' AND PARTITION_NAME = :name"
        )
        exists = db.session.execute(check_sql, {'name': partition_name}).scalar()

        if not exists:
            sql = text(
                f"ALTER TABLE audit_logs REORGANIZE PARTITION p_future INTO ("
                f"  PARTITION {partition_name} VALUES LESS THAN (TO_DAYS('{partition_date}')),"
                f"  PARTITION p_future VALUES LESS THAN MAXVALUE"
                f")"
            )
            db.session.execute(sql)
            db.session.commit()
            logger.info(f'[定时任务] 创建 audit_logs 分区: {partition_name}')

        # 删除 90 天前的分区
        cutoff = datetime.utcnow() - timedelta(days=90)
        old_partition = f"p{cutoff.strftime('%Y%m')}"

        check_sql = text(
            "SELECT COUNT(*) FROM INFORMATION_SCHEMA.PARTITIONS "
            "WHERE TABLE_NAME = 'audit_logs' AND PARTITION_NAME = :name"
        )
        if db.session.execute(check_sql, {'name': old_partition}).scalar():
            db.session.execute(text(f"ALTER TABLE audit_logs DROP PARTITION {old_partition}"))
            db.session.commit()
            logger.info(f'[定时任务] 删除 audit_logs 分区: {old_partition}')

    except Exception as e:
        logger.error(f'[定时任务] 分区维护失败: {e}')
        db.session.rollback()
*/
