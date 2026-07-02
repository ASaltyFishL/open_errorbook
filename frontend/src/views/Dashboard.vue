<template>
  <div class="dashboard">
    <!-- 欢迎横幅 -->
    <div class="welcome-banner">
      <div class="welcome-content">
        <div class="welcome-text">
          <h1>欢迎回来，{{ authStore.nickname || authStore.username }}</h1>
          <p>错题还有 {{ stats.pending }} 题没弄明白</p>
        </div>
        <div class="welcome-actions">
          <el-button type="primary" @click="goToOcr">
            <el-icon><Upload /></el-icon>
            上传错题
          </el-button>
          <el-button @click="goToPractice">
            <el-icon><EditPen /></el-icon>
            开始练习
          </el-button>
        </div>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-section">
      <div class="stats-grid">
        <div class="stat-card stat-solved" @click="goToMistakes('solved')">
          <div class="stat-icon-wrapper">
            <el-icon><Check /></el-icon>
          </div>
          <div class="stat-info">
            <span class="stat-value">{{ stats.solved }}</span>
            <span class="stat-label">已解决</span>
          </div>
        </div>
        
        <div class="stat-card stat-pending" @click="goToMistakes('pending')">
          <div class="stat-icon-wrapper">
            <el-icon><Clock /></el-icon>
          </div>
          <div class="stat-info">
            <span class="stat-value">{{ stats.pending }}</span>
            <span class="stat-label">待解决</span>
          </div>
        </div>
        
        <div class="stat-card stat-tags" @click="goToTags">
          <div class="stat-icon-wrapper">
            <el-icon><CollectionTag /></el-icon>
          </div>
          <div class="stat-info">
            <span class="stat-value">{{ stats.tags }}</span>
            <span class="stat-label">标签分类</span>
          </div>
        </div>
        
        <div class="stat-card stat-accuracy">
          <div class="stat-icon-wrapper">
            <el-icon><TrendCharts /></el-icon>
          </div>
          <div class="stat-info">
            <span class="stat-value">{{ stats.accuracy }}%</span>
            <span class="stat-label">正确率</span>
          </div>
          <div class="accuracy-ring">
            <el-progress type="circle" :percentage="stats.accuracy" :width="50" :stroke-width="4" :show-text="false" />
          </div>
        </div>
      </div>
    </div>

    <!-- 智能识别模块 -->
    <div class="ocr-section" id="ocr-module">
      <HomeOcrModule />
    </div>

    <!-- 复习提醒卡片 -->
    <el-card class="review-reminder-card" shadow="hover" v-if="reviewSchedule.length > 0 || todayReviewCount > 0">
      <template #header>
        <div class="card-header">
          <span class="header-title">
            <el-icon><AlarmClock /></el-icon>
            复习提醒
          </span>
          <el-tag v-if="todayReviewCount > 0" type="danger" effect="light">
            今日待复习 {{ todayReviewCount }} 项
          </el-tag>
        </div>
      </template>
      <div class="review-reminder-content">
        <div class="review-overview">
          <div class="review-stat">
            <div class="review-stat-value urgent">{{ todayReviewCount }}</div>
            <div class="review-stat-label">今日待复习</div>
          </div>
          <div class="review-stat">
            <div class="review-stat-value warning">{{ tomorrowReviewCount }}</div>
            <div class="review-stat-label">明日待复习</div>
          </div>
          <div class="review-stat">
            <div class="review-stat-value normal">{{ weekReviewCount }}</div>
            <div class="review-stat-label">本周待复习</div>
          </div>
        </div>
        <el-divider />
        <div class="review-schedule-list" v-if="reviewSchedule.length > 0">
          <div v-for="(item, index) in reviewSchedule.slice(0, 5)" :key="index" class="review-schedule-item">
            <div class="schedule-tag-info">
              <el-tag 
                :type="item.mastery_level === '陌生' ? 'danger' : item.mastery_level === '熟悉' ? 'warning' : 'success'" 
                size="small"
              >
                {{ item.mastery_level }}
              </el-tag>
              <span class="tag-name">{{ item.tag_name }}</span>
            </div>
            <div class="schedule-meta">
              <span class="mistake-count">{{ item.mistake_count }} 题</span>
              <span class="due-date" :class="{ 'overdue': item.days_until <= 0 }">
                {{ item.days_until === 0 ? '今天' : item.days_until === 1 ? '明天' : item.date }}
              </span>
            </div>
          </div>
        </div>
        <el-empty v-else description="暂无复习计划，继续保持学习！" :image-size="60" />
        <div class="review-actions" v-if="todayReviewCount > 0">
          <el-button type="primary" @click="startTodayReview">
            <el-icon><VideoPlay /></el-icon>
            开始今日复习
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 本周学习进度概览 -->
    <el-card class="recommend-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="header-title">
            <el-icon><Trophy /></el-icon>
            推荐练习
          </span>
          <el-button text @click="loadRecommendations">
            <el-icon><Refresh /></el-icon>
            换一批
          </el-button>
        </div>
      </template>
      <div v-loading="recommendLoading" class="recommend-content">
        <div v-if="recommendedMistakes.length > 0" class="recommend-list">
          <div
            v-for="item in recommendedMistakes"
            :key="item.id"
            class="recommend-item"
            @click="viewMistake(item)"
          >
            <div class="recommend-info">
              <h4 class="recommend-question">
                {{ item.question && item.question.length > 50 ? item.question.substring(0, 50) + '...' : (item.question || '无题目') }}
              </h4>
              <div class="recommend-meta">
                <el-tag
                  v-for="tag in (item.tags || []).slice(0, 2)"
                  :key="tag"
                  size="small"
                  type="info"
                >{{ tag }}</el-tag>
                <span class="recommend-score">推荐指数: {{ (item.score * 100).toFixed(0) }}%</span>
              </div>
            </div>
            <el-button type="primary" size="small" round @click.stop="startPracticeWith(item.id)">
              开始练习
            </el-button>
          </div>
        </div>
        <el-empty v-else description="暂无推荐题目，去添加错题吧" :image-size="80" />
        <div class="recommend-actions" v-if="recommendedMistakes.length > 0">
          <el-button type="primary" @click="startAllRecommended">
            <el-icon><EditPen /></el-icon>
            全部开始练习
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 练习历史记录 -->
    <el-card class="session-history-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="header-title">
            <el-icon><Timer /></el-icon>
            练习历史
          </span>
          <el-button text @click="router.push('/practice-history')">
            查看全部
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </template>
      <div v-loading="sessionsLoading" class="session-history-content">
        <div v-if="recentSessions.length > 0" class="session-list">
          <div
            v-for="session in recentSessions"
            :key="session.id"
            class="session-item"
            @click="router.push(`/practice-history?session=${session.id}`)"
          >
            <div class="session-left">
              <div class="session-type-badge" :class="`badge-${session.practice_type}`">
                {{ sessionTypeMap[session.practice_type] || '练习' }}
              </div>
              <div class="session-info">
                <h4 class="session-title">{{ session.title }}</h4>
                <span class="session-time">{{ formatSessionTime(session.start_time) }}</span>
              </div>
            </div>
            <div class="session-right">
              <div class="session-stats">
                <span class="session-count">{{ session.total_count }} 题</span>
                <span class="session-accuracy" :class="getAccuracyClass(session.accuracy)">
                  {{ session.accuracy }}%
                </span>
              </div>
              <el-tag
                :type="session.status === 'completed' ? 'success' : session.status === 'abandoned' ? 'info' : 'warning'"
                size="small"
              >
                {{ session.status === 'completed' ? '已完成' : session.status === 'abandoned' ? '已放弃' : '进行中' }}
              </el-tag>
            </div>
          </div>
        </div>
        <el-empty v-else description="还没有练习记录，去练习吧" :image-size="60" />
      </div>
    </el-card>

    <!-- 快捷操作 -->
    <el-card class="quick-actions-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span class="header-title">
              <el-icon><Lightning /></el-icon>
              快捷操作
            </span>
          </div>
        </template>
        <div class="quick-actions-grid">
          <div class="action-item" @click="goToOcr">
            <div class="action-icon upload">
              <el-icon><Upload /></el-icon>
            </div>
            <span>拍照上传</span>
          </div>
          <div class="action-item" @click="goToPractice">
            <div class="action-icon practice">
              <el-icon><EditPen /></el-icon>
            </div>
            <span>错题练习</span>
          </div>
          <div class="action-item" @click="goToAnalysis">
            <div class="action-icon analysis">
              <el-icon><DataAnalysis /></el-icon>
            </div>
            <span>数据分析</span>
          </div>
          <div class="action-item" @click="goToTags">
            <div class="action-icon tags">
              <el-icon><CollectionTag /></el-icon>
            </div>
            <span>标签管理</span>
          </div>
        </div>
      </el-card>

    <!-- 最近错题 -->
    <el-card class="recent-mistakes-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="header-title">
            <el-icon><Clock /></el-icon>
            最近添加的错题
          </span>
          <el-button type="primary" link @click="goToMistakes">
            查看全部
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </template>
      <div class="mistakes-list">
        <div v-for="mistake in recentMistakes" :key="mistake.id" class="mistake-item">
          <div class="mistake-subject" :class="getSubjectClass(mistake.subject)">
            {{ mistake.subject.substring(0, 1) }}
          </div>
          <div class="mistake-content">
            <h4 class="mistake-title">{{ mistake.title }}</h4>
            <div class="mistake-meta">
              <el-tag size="small" :type="getDifficultyType(mistake.difficulty)">
                {{ mistake.difficulty }}
              </el-tag>
              <span class="mistake-time">{{ mistake.created_at }}</span>
            </div>
          </div>
          <el-button type="primary" size="small" round @click="viewMistake(mistake)">
            查看详情
          </el-button>
        </div>
        <el-empty v-if="recentMistakes.length === 0" description="暂无错题记录" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/store/modules/auth'
import { mistakeApi, learningApi, recommendApi } from '@/api'
import { 
  Check, Clock, CollectionTag, TrendCharts,
  Lightning, Upload, EditPen, DataAnalysis,
  ArrowRight, AlarmClock, VideoPlay,
  Trophy, Refresh, Timer
} from '@element-plus/icons-vue'
import HomeOcrModule from '@/components/ocr/HomeOcrModule.vue'
import { formatDate, formatDateShort } from '@/utils/date'

const router = useRouter()
const authStore = useAuthStore()

const stats = reactive({
  solved: 0,
  pending: 0,
  tags: 0,
  accuracy: 0
})

const recentMistakes = ref([])

// 推荐练习数据
const recommendedMistakes = ref([])
const recommendLoading = ref(false)

// 练习历史数据
const recentSessions = ref([])
const sessionsLoading = ref(false)
const sessionTypeMap = {
  daily: '每日推荐',
  review: '复习',
  weakness: '薄弱点',
  custom: '自定义'
}

// 加载推荐练习
const loadRecommendations = async () => {
  recommendLoading.value = true
  try {
    const res = await recommendApi.getList({ limit: 5 })
    if (res && res.success) {
      recommendedMistakes.value = res.recommendations || []
    }
  } catch (error) {
    console.error('获取推荐错题失败:', error)
  } finally {
    recommendLoading.value = false
  }
}

// 复习计划数据
const reviewSchedule = ref([])

// 加载练习历史
const loadRecentSessions = async () => {
  sessionsLoading.value = true
  try {
    const res = await learningApi.getSessions({ page: 1, page_size: 5 })
    if (res && res.success) {
      recentSessions.value = res.items || []
    }
  } catch (error) {
    console.error('获取练习历史失败:', error)
  } finally {
    sessionsLoading.value = false
  }
}

const formatSessionTime = (isoStr) => formatDateShort(isoStr)

const getAccuracyClass = (accuracy) => {
  if (accuracy >= 80) return 'acc-high'
  if (accuracy >= 50) return 'acc-mid'
  return 'acc-low'
}

// 计算今日、明日、本周待复习数量
const todayReviewCount = computed(() => {
  return reviewSchedule.value.filter(item => item.days_until <= 0).reduce((sum, item) => sum + item.mistake_count, 0)
})

const tomorrowReviewCount = computed(() => {
  return reviewSchedule.value.filter(item => item.days_until === 1).reduce((sum, item) => sum + item.mistake_count, 0)
})

const weekReviewCount = computed(() => {
  return reviewSchedule.value.filter(item => item.days_until <= 7).reduce((sum, item) => sum + item.mistake_count, 0)
})

// 加载复习计划
const loadReviewSchedule = async () => {
  try {
    const res = await learningApi.getSchedule({ days_ahead: 7 })
    if (res && res.success) {
      reviewSchedule.value = res.schedule || []
    }
  } catch (error) {
    console.error('获取复习计划失败:', error)
  }
}

// 加载仪表盘统计数据
const loadDashboardStatistics = async () => {
  try {
    const res = await mistakeApi.getDashboardStatistics()
    if (res && res.success && res.statistics) {
      const statistics = res.statistics
      stats.solved = statistics.solved || 0
      stats.pending = statistics.pending || 0
      stats.tags = statistics.tags || 0
      stats.accuracy = statistics.accuracy || 0
    }
  } catch (error) {
    console.error('获取仪表盘统计失败:', error)
  }
}

// 加载最近错题
const loadRecentMistakes = async () => {
  try {
    const res = await mistakeApi.getMistakes({ page: 1, page_size: 5 })
    if (res && res.success) {
      const list = res.mistakes || []
      const diffMap = ['', '简单', '较简单', '中等', '较难', '困难']
      recentMistakes.value = list.map(m => ({
        id: m.id,
        title: m.question && m.question.length > 40 ? m.question.substring(0, 40) + '...' : (m.question || '无题目内容'),
        subject: (m.tags && m.tags.length > 0) ? m.tags[0] : '未分类',
        difficulty: diffMap[m.difficulty] || '中等',
        created_at: formatDate(m.created_at)
      }))
    }
  } catch (error) {
    console.error('获取最近错题失败:', error)
  }
}

// 开始今日复习
const startTodayReview = () => {
  router.push('/practice')
}

const goToOcr = () => {
  // 滚动到 OCR 模块
  const ocrSection = document.getElementById('ocr-module')
  if (ocrSection) {
    ocrSection.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

const goToPractice = () => {
  router.push('/practice')
}

const startAllRecommended = () => {
  if (recommendedMistakes.value.length > 0) {
    const ids = recommendedMistakes.value.map(m => m.id)
    router.push({ path: '/practice', query: { recommended_ids: ids.join(',') } })
  } else {
    router.push('/practice')
  }
}

const startPracticeWith = (mistakeId) => {
  // 从推荐列表中获取当前推荐题目IDs，直接进入练习模式
  const ids = recommendedMistakes.value.map(m => m.id)
  router.push({ 
    path: '/practice', 
    query: { 
      recommended_ids: ids.join(','),
      start_from: mistakeId
    } 
  })
}

const goToMistakes = (filter) => {
  router.push({ path: '/mistakes', query: filter ? { status: filter } : {} })
}

const goToTags = () => {
  router.push('/tags')
}

const goToAnalysis = () => {
  router.push('/analysis')
}

const viewMistake = (mistake) => {
  router.push({ path: '/mistakes', query: { id: mistake.id } })
}

const getSubjectClass = (subject) => {
  // 根据标签名首字动态生成颜色类
  const colorMap = {
    '语': 'chinese',
    '数': 'math',
    '英': 'english',
    '物': 'physics',
    '化': 'chemistry',
    '生': 'biology'
  }
  const firstChar = subject ? subject.substring(0, 1) : ''
  return colorMap[firstChar] || 'default'
}

const getDifficultyType = (difficulty) => {
  const map = {
    '简单': 'success',
    '中等': 'warning',
    '困难': 'danger'
  }
  return map[difficulty] || 'info'
}

onMounted(() => {
  loadDashboardStatistics()
  loadRecentMistakes()
  loadReviewSchedule()
  loadRecommendations()
  loadRecentSessions()
})
</script>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 24px;
  padding-bottom: 24px;
}

/* 欢迎横幅 */
.welcome-banner {
  background: linear-gradient(135deg, #1a6fc4 0%, #2e82d4 45%, #217acc 100%);
  border-radius: 10px;
  padding: 24px 32px;
  color: #fff;
}

.welcome-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.welcome-text h1 {
  font-size: 20px;
  font-weight: 600;
  margin-bottom: 4px;
}

.welcome-text p {
  font-size: 14px;
  opacity: 0.9;
}

.welcome-actions {
  display: flex;
  gap: 12px;
}

/* 统计卡片 */
.stats-section {
  margin: 0 -4px;
}

.stats-grid {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1.6fr) minmax(0, 1.2fr) minmax(0, 1.8fr);
  gap: 16px;
}

.stat-card {
  background: #fff;
  border-radius: 10px;
  padding: 20px;
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 16px;
  cursor: pointer;
  transition: transform 0.22s cubic-bezier(0.34, 1.04, 0.64, 1), box-shadow 0.22s cubic-bezier(0.25, 0.46, 0.45, 0.94);
  border: 1px solid #ebeef5;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.1);
}

.stat-icon-wrapper {
  width: 48px;
  height: 48px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  color: #fff;
}

.stat-solved .stat-icon-wrapper { background: #67C23A; }
.stat-pending .stat-icon-wrapper { background: #E6A23C; }
.stat-tags .stat-icon-wrapper { background: #409EFF; }
.stat-accuracy .stat-icon-wrapper { background: #909399; }

.stat-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.quick-actions-card,
.recent-mistakes-card {
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.quick-actions-card :deep(.el-card__header),
.recent-mistakes-card :deep(.el-card__header) {
  border-bottom: 1px solid #ebeef5;
  padding: 16px 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.header-title .el-icon {
  color: #409EFF;
}

/* 快捷操作 */
.quick-actions-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  padding: 8px 0;
}

.action-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 16px 12px;
  border-radius: 4px;
  background: #f5f7fa;
  cursor: pointer;
  transition: all 0.2s;
}

.action-item:hover {
  background: #ecf5ff;
}

.action-icon {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  color: #fff;
}

.action-icon.upload { background: #409EFF; }
.action-icon.practice { background: #F56C6C; }
.action-icon.analysis { background: #67C23A; }
.action-icon.tags { background: #E6A23C; }

.action-item span {
  font-size: 13px;
  font-weight: 500;
  color: #606266;
}

/* 最近错题 */
.mistakes-list {
  display: flex;
  flex-direction: column;
}

.mistake-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px 0;
  border-bottom: 1px solid #f0f0f0;
  transition: background 0.2s ease;
}

.mistake-item:last-child {
  border-bottom: none;
}

.mistake-item:hover {
  background: #fafafa;
  margin: 0 -24px;
  padding-left: 24px;
  padding-right: 24px;
}

.mistake-subject {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 600;
  color: #fff;
  flex-shrink: 0;
}

.mistake-subject.math { background: #409EFF; }
.mistake-subject.physics { background: #F56C6C; }
.mistake-subject.chemistry { background: #67C23A; }
.mistake-subject.biology { background: #E6A23C; }
.mistake-subject.english { background: #909399; }
.mistake-subject.chinese { background: #9b59b6; }
.mistake-subject.default { background: #909399; }

.mistake-content {
  flex: 1;
  min-width: 0;
}

.mistake-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.mistake-meta {
  display: flex;
  align-items: center;
  gap: 12px;
}

.mistake-time {
  font-size: 13px;
  color: #9ca3af;
}

/* 复习提醒卡片 */
.review-reminder-card {
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.review-reminder-card :deep(.el-card__header) {
  border-bottom: 1px solid #ebeef5;
  padding: 16px 20px;
  background: linear-gradient(135deg, #f5f7fa 0%, #fff 100%);
}

.review-reminder-content {
  padding: 8px 0;
}

.review-overview {
  display: flex;
  justify-content: space-around;
  padding: 12px 0;
}

.review-stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.review-stat-value {
  font-size: 28px;
  font-weight: 700;
}

.review-stat-value.urgent {
  color: #F56C6C;
}

.review-stat-value.warning {
  color: #E6A23C;
}

.review-stat-value.normal {
  color: #409EFF;
}

.review-stat-label {
  font-size: 13px;
  color: #909399;
}

.review-schedule-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 16px;
}

.review-schedule-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 8px;
  transition: all 0.2s;
}

.review-schedule-item:hover {
  background: #ecf5ff;
}

.schedule-tag-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.tag-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.schedule-meta {
  display: flex;
  align-items: center;
  gap: 16px;
}

.mistake-count {
  font-size: 13px;
  color: #606266;
  background: #fff;
  padding: 4px 8px;
  border-radius: 4px;
}

.due-date {
  font-size: 13px;
  color: #909399;
}

.due-date.overdue {
  color: #F56C6C;
  font-weight: 600;
}

.review-actions {
  display: flex;
  justify-content: center;
  padding-top: 8px;
}

/* 推荐练习 */
.recommend-card {
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.recommend-card :deep(.el-card__header) {
  border-bottom: 1px solid #ebeef5;
  padding: 16px 20px;
}

/* 推荐练习 */
.recommend-content {
  min-height: 120px;
}

.recommend-list {
  display: flex;
  flex-direction: column;
}

.recommend-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 0;
  border-bottom: 1px solid #f0f0f0;
  cursor: pointer;
  transition: background 0.2s;
}

.recommend-item:last-child {
  border-bottom: none;
}

.recommend-item:hover {
  background: #fafafa;
  margin: 0 -20px;
  padding-left: 20px;
  padding-right: 20px;
}

.recommend-info {
  flex: 1;
  min-width: 0;
}

.recommend-question {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  margin: 0 0 6px 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.recommend-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.recommend-score {
  font-size: 12px;
  color: #E6A23C;
  font-weight: 500;
}

.recommend-actions {
  display: flex;
  justify-content: center;
  padding-top: 12px;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .welcome-banner {
    padding: 24px;
  }
  
  .welcome-text h1 {
    font-size: 22px;
  }
  
  .welcome-actions {
    flex-direction: column;
  }
  
  .stats-grid {
    grid-template-columns: 1fr;
  }
  
  .quick-actions-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
  
  .action-item {
    padding: 16px 8px;
  }
}

/* 练习历史卡片 */
.session-history-card .session-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.session-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-radius: 8px;
  background: #fafafa;
  cursor: pointer;
  transition: background 0.2s;
}

.session-item:hover {
  background: #f0f5ff;
}

.session-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.session-type-badge {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 4px;
  color: #fff;
  white-space: nowrap;
}

.badge-daily { background: #409eff; }
.badge-review { background: #67c23a; }
.badge-weakness { background: #e6a23c; }
.badge-custom { background: #909399; }

.session-info h4 {
  margin: 0;
  font-size: 14px;
  color: #303133;
}

.session-time {
  font-size: 12px;
  color: #909399;
}

.session-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.session-stats {
  text-align: right;
}

.session-count {
  font-size: 13px;
  color: #606266;
  margin-right: 8px;
}

.session-accuracy {
  font-weight: 600;
  font-size: 14px;
}

.acc-high { color: #67c23a; }
.acc-mid { color: #e6a23c; }
.acc-low { color: #f56c6c; }
</style>