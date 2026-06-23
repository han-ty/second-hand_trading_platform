# 河北民族师范学院 · 校园二手交易平台

基于 Flask + Jinja2 + Bootstrap 5 + MySQL 的校内二手交易平台。实名学号认证、站内实时沟通、管理员全程护航。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Flask 3.x |
| 模板引擎 | Jinja2（SSR） |
| 前端样式 | Bootstrap 5.3 + 自定义 CSS |
| 数据库 | MySQL 8.0 + SQLAlchemy ORM |
| 缓存/会话 | Redis（可选，不影响核心功能） |
| 迁移工具 | Flask-Migrate |
| 定时任务 | APScheduler |
| NLP 分词 | jieba + fastText |
| 内容审核 | 阿里云 Green + OCR |

## 环境要求

- **Python** 3.10+
- **MySQL** 8.0+（需提前安装并运行）
- **Redis** 7.0+（可选，不可用时不阻塞启动）

## 克隆后操作步骤

### 1. 克隆项目

```bash
git clone <仓库地址> shixun
cd shixun
```

### 2. 创建并激活虚拟环境

**Windows：**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux：**
```bash
python3 -m venv venv
source venv/bin/activate
```

激活成功后，终端提示符前会出现 `(venv)` 标识。

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

> MySQL 连接驱动 `mysqlclient` 在 Windows 上编译安装可能失败，可使用预编译 wheel：
> ```bash
> pip install mysqlclient --only-binary :all:
> ```
> 或改用 `pymysql`：`pip install pymysql`，然后将连接字符串前缀从 `mysql+mysqldb` 改为 `mysql+pymysql`。

### 4. 配置环境变量

项目根目录已有 `.env` 模板文件，修改其中的数据库连接信息：

```bash
# 必须修改的配置项
DB_USER=root              # 你的 MySQL 用户名
DB_PASSWORD=your_password # 你的 MySQL 密码
DB_HOST=localhost         # 数据库地址
DB_PORT=3306              # 数据库端口
DB_NAME=shixun_db         # 数据库名称

# 安全相关（生产环境务必修改）
SECRET_KEY=change-this-in-production

# 阿里云 API（可选，不配置则内容审核功能不可用）
# ALIBABA_CLOUD_ACCESS_KEY_ID=your_key
# ALIBABA_CLOUD_ACCESS_KEY_SECRET=your_secret
```

### 5. 创建 MySQL 数据库

登录 MySQL 执行：

```sql
CREATE DATABASE shixun_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

也可以用 Navicat、DBeaver 等图形化工具创建，字符集选 `utf8mb4`，排序规则选 `utf8mb4_unicode_ci`。

### 6. 初始化数据表 + 基础数据

```bash
python scripts/init_db.py
```

这条命令会：
- 根据 models 定义自动创建所有数据表
- 导入 6 个商品分类（教材、电子产品、生活用品、服饰鞋包、运动器材、其他）

成功输出示例：
```
连接数据库: mysql+mysqldb://root:***@localhost:3306/shixun_db
正在创建数据表...
✓ 数据表创建完成
✓ 分类数据已导入 (6 个)
```

### 7. 创建测试账号

```bash
python scripts/seed_data.py
```

### 8. 启动开发服务器

```bash
python run.py
```

访问 **http://localhost:5000** 即可看到首页。

## 测试账号

| 角色 | 学号 | 初始密码 | 说明 |
|------|------|----------|------|
| 管理员 | `2023030642006` | `0` | 首次登录强制修改密码 |
| 普通用户 | `2023030642007` | `0` | 首次登录强制修改密码 |

管理员可访问后台面板：http://localhost:5000/admin/dashboard

## 项目结构

```
shixun/
├── .env                          # 环境变量（不提交 Git）
├── .gitignore
├── requirements.txt              # Python 依赖清单
├── run.py                        # 应用启动入口
├── app/
│   ├── __init__.py               # 应用工厂（create_app）
│   ├── config.py                 # 配置类（开发/生产/测试）
│   ├── extensions.py             # Flask 扩展初始化
│   ├── models/                   # 数据模型层
│   │   ├── __init__.py           # 模型注册 + 导出
│   │   ├── user.py               # 用户
│   │   ├── whitelist.py          # 白名单（学号准入）
│   │   ├── product.py            # 商品 / 分类 / 图片
│   │   ├── favorite.py           # 收藏
│   │   ├── transaction.py        # 交易
│   │   ├── review.py             # 评价
│   │   ├── report.py             # 举报
│   │   ├── announcement.py       # 公告
│   │   ├── message.py            # 私信
│   │   ├── audit_log.py          # 审计日志
│   │   ├── api_log.py            # API 调用日志
│   │   ├── forbidden_word.py     # 自定义违禁词
│   │   ├── ocr_result.py         # OCR 识别结果
│   │   └── events.py             # ORM 事件监听
│   ├── routes/                   # 路由蓝图层
│   │   ├── main.py               # 首页（商品浏览 + 筛选）
│   │   ├── auth.py               # 登录 / 注册 / 密码修改
│   │   ├── product.py            # 商品发布 / 编辑 / 详情
│   │   ├── user.py               # 个人中心 / 收藏
│   │   ├── transaction.py        # 交易流程
│   │   ├── review.py             # 评价系统
│   │   ├── report.py             # 举报系统
│   │   ├── message.py            # 私信 / 聊天
│   │   ├── admin.py              # 管理后台
│   │   └── api.py                # API 接口
│   ├── services/                 # 业务逻辑层
│   │   ├── audit_service.py      # 审计服务
│   │   ├── content_check.py      # 内容审核（阿里云）
│   │   ├── ocr_service.py        # OCR 图片识别
│   │   ├── nlp_service.py        # NLP 文本分析
│   │   ├── local_filter.py       # 本地敏感词过滤
│   │   ├── reputation.py         # 信誉分计算
│   │   └── scheduler.py          # 定时任务调度
│   ├── middleware/               # 中间件
│   │   └── audit.py              # 请求审计日志
│   ├── templates/                # Jinja2 模板
│   │   ├── base.html             # 基础布局
│   │   ├── main/
│   │   │   └── index.html        # 首页
│   │   ├── auth/                 # 认证相关页面
│   │   ├── product/              # 商品相关页面
│   │   ├── user/                 # 用户相关页面
│   │   ├── admin/                # 管理后台页面
│   │   ├── message/              # 消息页面
│   │   ├── transaction/          # 交易页面
│   │   ├── review/               # 评价页面
│   │   ├── report/               # 举报页面
│   │   └── errors/               # 错误页面（403/404/500）
│   └── static/                   # 静态资源
│       ├── css/
│       │   └── style.css         # 全局样式
│       ├── js/                   # JavaScript
│       └── uploads/              # 用户上传文件
├── scripts/                      # 工具脚本
│   ├── init_db.py                # 数据库初始化
│   ├── seed_data.py              # 测试数据生成
│   ├── import_whitelist.py       # 白名单批量导入
│   ├── test_aliyun_api.py        # 阿里云 API 连通性测试
│   └── audit_logs_partition.sql  # 审计日志分区 SQL
└── tests/                        # 测试用例
    ├── __init__.py
    └── test_auth.py
```

## 开发环境切换

项目默认以 **开发模式** 运行（`DEBUG=True`），配置文件在 `app/config.py`：

| 环境 | 配置类 | `DEBUG` | 数据库 |
|------|--------|---------|--------|
| development | `DevelopmentConfig` | ✅ | MySQL (`.env`) |
| production | `ProductionConfig` | ❌ | MySQL (`.env`) |
| testing | `TestingConfig` | ❌ | SQLite 内存 |

启动时指定环境：
```bash
# 方式1：修改 .env 中的 FLASK_ENV
# FLASK_ENV=development  → 开发模式
# FLASK_ENV=production   → 生产模式

# 方式2：通过环境变量
# Windows
set FLASK_ENV=production && python run.py

# macOS / Linux
FLASK_ENV=production python run.py
```

Gunicorn 部署（生产环境）：
```bash
gunicorn -w 4 -b 0.0.0.0:5000 run:app
```

## 常见问题

### MySQL 连接失败

```
sqlalchemy.exc.OperationalError: (2003, "Can't connect to MySQL server")
```

- 确认 MySQL 服务已启动
- 检查 `.env` 中的 `DB_HOST`、`DB_PORT` 是否正确
- 确认用户名密码匹配

### mysqlclient 安装失败 (Windows)

```
error: Microsoft Visual C++ 14.0 or greater is required
```

解决方案之一（推荐）：改用 PyMySQL
```bash
pip uninstall mysqlclient
pip install pymysql
```
然后修改 `app/config.py` 中第 22 行，将 `mysql+mysqldb` 改为 `mysql+pymysql`。

### Redis 连接失败

```
redis.exceptions.ConnectionError
```

不影响核心功能启动。如需使用 Redis，确保 Redis 服务已启动并检查 `.env` 中的 `REDIS_URL`。

### 端口被占用

```
OSError: [Errno 10048] Address already in use
```

修改 `run.py` 中的 `port` 参数，或先释放端口：
```bash
# Windows 查看占用 5000 端口的进程
netstat -ano | findstr :5000
# 终止对应 PID
taskkill /PID <PID> /F
```

### 模板中静态资源加载异常

确认 `app/static/` 目录存在且 `uploads` 子目录有 `.gitkeep` 文件。若缺少，手动创建：
```bash
mkdir -p app/static/uploads
echo "" > app/static/uploads/.gitkeep
```

## 许可证

仅限河北民族师范学院内部教学与学习使用。
