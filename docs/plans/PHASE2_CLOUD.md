# 阶段二详细计划书：云联 (Cloud Connection)

## 1. 目标概述
本阶段标志着 lit_metrics 从单机工具向**联网平台**的转型。
我们将搭建能够支撑商业化运营的后端服务，打通“账号体系”，实现用户身份验证和基础的云端数据同步。

## 2. 核心里程碑 (Milestones)

### M1: 后端基础设施 (Backend Infrastructure)
- [ ] **API Gateway**: 基于 **FastAPI** 搭建高性能后端。
- [ ] **数据库设计**: 使用 **PostgreSQL** 设计用户表 (`users`)、订阅表 (`subscriptions`) 和使用记录表 (`usage_logs`).
- [ ] **部署环境**: Docker + Docker Compose 编排，准备云服务器环境。

### M2: 认证与安全 (Auth & Security)
- [ ] 实现注册/登录接口 (JWT Token 机制)。
- [ ] 客户端 (Streamlit) 集成登录页面，本地持久化 Token。
- [ ] 密码加密存储 (bcrypt) 与 API 接口鉴权中间件。

### M3: 云端配置漫游 (Cloud Sync)
- [ ] **配置同步**: 将用户的 API Key 设置、常用 Prompt 模板同步至云端数据库。
- [ ] **多端一致性**: 用户在 A 电脑登录后，B 电脑自动拉取最新配置。

### M4: 基础云服务 (Basic Cloud Services)
- [ ] **API 代理池 (基础版)**: 服务端维护一个小的 LLM Key 池。
- [ ] 允许受通过验证的客户端通过服务端转发请求（为阶段三做准备）。

## 3. 技术实施细节
- **服务端**: FastAPI, SQLAlchemy (ORM), Pydantic.
- **数据库**: PostgreSQL (主库), Redis (缓存 session/token).
- **通信协议**: RESTful API (HTTPS).
- **客户端改造**: 封装 `APIClient` 类，处理网络请求与 Token 刷新。

## 4. 交付物清单
1.  部署好的 `lit-server` 后端服务。
2.  带有“用户中心”功能的 `lit-client` v2.0。
3.  后端 API 接口文档 (Swagger/OpenAPI)。

## 5. 预计周期
- **总时长**: 4-5 周
- **第 1-2 周**: 后端框架搭建与数据库设计。
- **第 3 周**: 认证系统开发联调。
- **第 4-5 周**: 客户端登录集成与配置同步功能。
