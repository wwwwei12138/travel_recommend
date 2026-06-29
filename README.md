# 旅游景点智能推荐系统

基于图像识别与自然语言处理的旅游景点智能推荐系统，结合百度AI图像识别和DeepSeek大模型，为用户提供个性化的旅游推荐服务。

## 项目简介

本项目是一个智能旅游推荐系统，支持以下功能：
- **图像识别推荐**：上传景点照片，系统自动识别并推荐相似景点
- **文本推荐**：输入文字描述（如"人少凉快的地方"），系统分析偏好并推荐景点
- **AI智能问答**：内置旅游助手，解答用户关于景点的各种问题
- **内容安全审核**：自动过滤违规内容，保障系统安全
- **OCR图文识别**：识别门票、路牌等图片中的文字信息

## 技术栈

### 后端
| 技术 | 用途 |
|------|------|
| Python 3.10+ | 主编程语言 |
| FastAPI | Web框架，自动生成API文档 |
| MySQL 8.0 | 结构化数据存储 |
| Redis 7 | 热点数据缓存 |
| SQLAlchemy | ORM框架 |

### AI与NLP
| 技术 | 用途 |
|------|------|
| 百度AI地标识别API | 景点图片识别 |
| DeepSeek API | 智能问答、内容审核、OCR解析 |
| jieba | 中文分词 |
| SnowNLP | 情感分析 |

### 前端
| 技术 | 用途 |
|------|------|
| Vue 3 | 前端框架 |
| Vite | 构建工具 |
| Axios | HTTP请求 |

### 部署
| 技术 | 用途 |
|------|------|
| Docker | 容器化运行环境 |
| Docker Compose | 多容器编排管理 |
| Nginx | 前端静态文件托管与反向代理 |

## 快速开始

### 环境要求

- Docker 24.0+ & Docker Compose 2.20+（推荐）
- 或手动部署：Python 3.10+、Node.js 18+、MySQL 8.0、Redis 7.0
- Git

### 方式一：Docker 部署（推荐）

```bash
# 1. 克隆项目
git clone https://gitee.com/wwwwei12138/travel-recommend-system.git
cd travel-recommend-system

# 2. 配置环境变量
# 编辑 backend/.env 文件，填入你的百度API Key 和 DeepSeek API Key

# 3. 一键启动所有服务（会自动初始化数据库和表结构）
docker compose up -d

# 4. 导入完整演示数据（75个景点 + 路线 + 美食 + 评论）
docker compose exec backend python seed_data.py

# 5. 查看服务状态
docker compose ps

# 6. 访问服务
# 前端页面: http://localhost
# 后端API: http://localhost:8000
# API文档: http://localhost:8000/docs

# 7. 停止服务
docker compose down
```

### 方式二：手动部署

#### 1. 后端配置与启动

```bash
# 进入后端目录
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
copy .env.example .env
# 编辑 .env，填入你的百度API Key 和 DeepSeek API Key

# 初始化数据库（创建表结构）
python init_db.py

# 导入完整演示数据（75个景点 + 路线 + 美食 + 评论）
python seed_data.py

# 启动后端服务
uvicorn app:app --reload --port 8000
```

后端启动后，访问 http://localhost:8000/docs 查看API文档。

#### 2. 前端配置与启动

```bash
# 打开新终端，进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端启动后，访问 http://localhost:5173 即可使用系统。

#### 3. 服务地址一览

| 服务 | 地址 | 端口 |
|------|------|------|
| 后端API | http://localhost:8000 | 8000 |
| API文档 | http://localhost:8000/docs | 8000 |
| 前端页面 | http://localhost:5173 | 5173 |

## API接口文档

### 基础信息
- 基础URL：`http://localhost:8000/api/v1`
- 响应格式：JSON

### 接口列表

| 方法 | 路径 | 功能 |
|------|------|------|
| POST | `/recommend/by-image` | 图像识别推荐 |
| POST | `/recommend/by-text` | 文本推荐 |
| GET | `/spot/{id}` | 景点详情 |
| GET | `/spots` | 获取景点列表（分页） |
| POST | `/chat` | AI智能问答 |
| POST | `/moderate` | 内容审核 |
| POST | `/ocr/parse` | OCR识别 |

### 响应格式

```json
{
  "code": 200,
  "message": "success",
  "data": { ... }
}
```

## 环境变量说明

创建 `backend/.env` 文件，配置以下变量：

```env
# 百度API配置
BAIDU_APP_ID=你的AppID
BAIDU_API_KEY=你的APIKey
BAIDU_SECRET_KEY=你的SecretKey

# DeepSeek 配置
DEEPSEEK_API_KEY=你的DeepSeek_API_Key

# 数据库配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=你的密码
MYSQL_DATABASE=travel_recommend

# Redis配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# 应用配置
APP_NAME=TravelRecommend
APP_VERSION=1.0.0
DEBUG=True
```

## 团队分工

| 角色 | 职责 |
|------|------|
| 组长/架构师 | 项目统筹、接口定义、后端框架 |
| 图像识别工程师 | 百度API集成、图像识别服务 |
| NLP工程师 | 文本分析、推荐算法 |
| 后端开发 | 数据库设计、数据接口 |
| 前端开发 | 页面开发、接口调用 |

## 文档清单

本项目包含以下5份符合GB/T 8567标准的文档：

1. [需求分析文档](docs/需求分析文档.md)
2. [系统总体设计文档](docs/系统总体设计文档.md)
3. [数据库设计文档](docs/数据库设计文档.md)
4. [详细设计说明文档](docs/详细设计说明文档.md)
5. [项目管理文档](docs/项目管理文档.md)

## 常见问题

### Q1：前端无法调用后端接口？
确保后端已启动在8000端口，且前端`vite.config.js`中配置了代理。

### Q2：百度API调用失败？
检查`.env`中的API Key是否正确，以及是否开通了地标识别服务。

### Q3：DeepSeek API返回余额不足？
登录DeepSeek平台充值或激活免费额度，价格极低。

### Q4：Docker启动后无法访问？
确保Docker Desktop已启动，且端口（80、8000、3306、6379）未被占用。可执行 `docker compose logs` 查看详细日志。