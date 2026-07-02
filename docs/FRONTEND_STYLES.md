# 前端样式分布文档

## 概述

前端样式已演进为较大规模，分布在 3 个层级：全局样式、布局样式、页面/组件 scoped 样式。所有 `.vue` 组件均使用 `<style scoped>` 限定作用域，仅 `App.vue` 包含非 scoped 全局样式。具体行数不再手工维护，请以源码为准。

---

## 1. 全局样式

### 样式加载入口：`src/main.js`

```javascript
import 'element-plus/dist/index.css'   // Element Plus 组件库样式
import './styles/global.scss'           // 自定义全局样式
```

### `src/styles/global.scss`（~500 行）

项目核心样式文件，包含以下区块：

| 区块 | 内容 |
|------|------|
| CSS 变量（`:root`） | 主色、功能色、文字色、背景色、边框、阴影、圆角、间距、字体、过渡动画 |
| 全局 Reset | `*` box-sizing、html 字号/抗锯齿、body 字体/背景色 |
| 标题样式 | h1–h4 字号、字重 |
| Element Plus 覆盖 | 卡片、按钮、输入框、表格、标签、对话框、消息、分页的样式定制 |
| 工具类 | `.page-header`、`.filter-bar`、`.stats-grid`、`.stat-card` 等可复用类 |
| 统计图标 | `.stat-icon` 各色变体（primary / success / warning / danger / info） |
| 图表容器 | `.charts-grid`、`.chart-card`、`.chart-container` |
| 动画关键帧 | `fadeIn`、`slideUp`、`pulse` + Vue 过渡类 `fade-*`、`slide-*` |
| 响应式断点 | 1024px / 768px / 480px |
| 滚动条美化 | webkit 滚动条圆角样式 |
| 打印样式 | `@media print` 隐藏侧边栏和操作按钮 |

### `src/App.vue`（~15 行，非 scoped）

全局 reset 补充：`#app` 最小高度、body 字体族声明、背景色。

### `src/assets/`

静态资源目录存在，但主样式入口仍是 `src/styles/global.scss`。

---

## 2. 布局样式

| 文件 | 复杂度 | 职责 |
|------|------|------|
| `src/layouts/MainLayout.vue` | 中 | 用户端整体布局：侧边栏、顶部导航、内容区、菜单折叠动画 |
| `src/layouts/AdminLayout.vue` | 低 | 管理后台布局：简化版侧边栏 + 内容区 |

---

## 3. 页面样式

### 用户端页面

| 页面 | 文件路径 | 复杂度 | 样式说明 |
|------|----------|------|----------|
| 首页仪表盘 | `src/views/Dashboard.vue` | 高 | 统计卡片、OCR 快捷入口、推荐列表、欢迎区域、响应式网格 |
| 注册 | `src/views/Register.vue` | 中 | 注册表单居中布局、背景与表单卡片动画 |
| 知识图谱 | `src/views/KnowledgeGraph.vue` | 中 | 力导向图容器、图例面板、节点/边样式、统计侧栏 |
| 练习答题 | `src/views/Practice.vue` | 高 | 题目卡片、选项按钮、正误反馈色、进度条 |
| 练习历史 | `src/views/PracticeHistory.vue` | 中 | 场次列表卡片、详情抽屉、答题记录时间轴 |
| 错题管理 | `src/views/Mistakes.vue` | 高 | 筛选栏、错题卡片列表、OCR 缩略图、高级筛选折叠面板 |
| 用户登录 | `src/views/Login.vue` | 中 | 登录表单居中、背景与卡片阴影 |
| 标签管理 | `src/views/Tags.vue` | 中 | 标签树形列表、新增/编辑表单、类型颜色标记 |
| 数据分析 | `src/views/Analysis.vue` | 高 | 图表网格、筛选行、日期选择器排列 |

### 管理后台页面

| 页面 | 文件路径 | 复杂度 | 样式说明 |
|------|----------|------|----------|
| 管理员登录 | `src/views/admin/AdminLogin.vue` | 低 | 复用 Login 风格，简化布局 |
| 管理后台概览 | `src/views/admin/AdminDashboard.vue` | 低 | 统计卡片间距，大部分复用 global.scss 工具类 |
| 用户详情 | `src/views/admin/AdminUserDetail.vue` | 中 | 详情页局部样式，依赖 Element Plus 组件布局 |
| 用户管理 | `src/views/admin/AdminUsers.vue` | 中 | 列表页局部样式，依赖 Element Plus 组件布局 |

### 设置页面

| 页面 | 文件路径 | 复杂度 | 样式说明 |
|------|----------|------|----------|
| API 密钥管理 | `src/views/settings/ApiSettings.vue` | 高 | 配置卡片、激活状态标记、密钥遮罩 |
| 个人设置 | `src/views/settings/ProfileSettings.vue` | 低 | 表单最大宽度约束 |
| 系统配置 | `src/views/settings/SystemSettings.vue` | 低 | 表单最大宽度约束 |
| 设置导航 | `src/views/Settings.vue` | 低 | 选项卡容器 padding |

---

## 4. 组件样式

| 组件 | 文件路径 | 复杂度 | 样式说明 |
|------|----------|------|----------|
| OCR 上传 | `src/components/ocr/OcrUpload.vue` | 中 | 裁剪器容器、上传拖拽区、识别结果展示 |
| 错题表单 | `src/components/mistake/MistakeForm.vue` | 低 | 对话框内表单、选项动态输入、图片预览 |
| 首页 OCR | `src/components/ocr/HomeOcrModule.vue` | 低 | 仪表盘内嵌 OCR 入口样式 |
| 标签表单 | `src/components/tag/TagForm.vue` | 低 | 对话框表单极简样式 |
| 标签选择器 | `src/components/tag/TagSelector.vue` | 低 | 选择器外边距 |

---

## 5. 样式层级关系

```
Element Plus 默认样式                     ← main.js 导入
  ↓ 覆盖
global.scss（CSS 变量、Reset、工具类）     ← main.js 导入
  ↓ 覆盖
App.vue 全局样式（非 scoped）
  ↓ 叠加
Layout scoped 样式（MainLayout / AdminLayout）
  ↓ 叠加
Page / Component scoped 样式（各 .vue 文件）
```

## 6. 设计约定

| 约定 | 说明 |
|------|------|
| 变量系统 | 所有颜色、间距、圆角通过 `:root` CSS 变量控制，修改 `global.scss` 可全局换肤 |
| scoped 隔离 | 所有页面和组件的 `<style>` 均为 `scoped`，避免样式泄漏 |
| Element Plus 定制 | 通过 `global.scss` 中的全局选择器覆盖 Element Plus 默认样式 |
| 响应式 | `global.scss` 定义 3 个断点，部分页面（Dashboard、MainLayout）有自己的媒体查询 |
| SCSS 使用 | 仅 `global.scss`、`Register.vue`、`Practice.vue` 使用 SCSS 语法，其余为纯 CSS |

## 7. 当前状态提醒

- 当前前端样式仍保留较多旧主题痕迹。
- `global.scss` 仍存在 Element Plus 默认蓝色与偏蓝紫视觉配置。
- 这与仓库 `AGENTS.md` 的新视觉约束并未完全对齐。
- 后续改版时，应以 `AGENTS.md` 作为更高优先级约束。
