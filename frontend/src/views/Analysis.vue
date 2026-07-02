<template>
  <div class="analysis">
    <el-card class="analysis-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>错题分析</span>
          <div class="filter-controls">
            <el-date-picker
              v-model="dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              size="small"
              value-format="YYYY-MM-DD"
              :shortcuts="dateShortcuts"
              @change="handleFilterChange"
            />
            <el-select v-model="filterType" placeholder="题型" size="small" clearable @change="handleFilterChange">
              <el-option
                v-for="qt in questionTypeOptions"
                :key="qt.value"
                :label="qt.label"
                :value="qt.value"
              />
            </el-select>
            <el-select v-model="filterReason" placeholder="错因" size="small" clearable @change="handleFilterChange">
              <el-option
                v-for="er in errorReasonOptions"
                :key="er.value"
                :label="er.label"
                :value="er.value"
              />
            </el-select>
          </div>
        </div>
      </template>
      
      <div class="charts-container">
        <el-card class="chart-card" shadow="hover">
          <template #header>
            <span>错题难度分布</span>
          </template>
          <div class="chart-wrapper" ref="difficultyChartRef"></div>
        </el-card>
        
        <el-card class="chart-card" shadow="hover">
          <template #header>
            <span>错题题型分布</span>
          </template>
          <div class="chart-wrapper" ref="typeChartRef"></div>
        </el-card>

        <el-card class="chart-card" shadow="hover">
          <template #header>
            <span>错因分布</span>
          </template>
          <div class="chart-wrapper" ref="errorReasonChartRef"></div>
        </el-card>
        
        <el-card class="chart-card full-width" shadow="hover">
          <template #header>
            <span>错题趋势（最近30天）</span>
          </template>
          <div class="chart-wrapper large" ref="trendChartRef"></div>
        </el-card>
      </div>
    </el-card>

    <!-- 知识点掌握概览 -->
    <div class="mastery-overview-section">
      <div class="mastery-overview-header">
        <h3 class="mastery-overview-title">
          <el-icon><Share /></el-icon>
          知识点掌握概览
        </h3>
        <el-button text @click="router.push('/knowledge-graph')">
          查看知识图谱
          <el-icon><ArrowRight /></el-icon>
        </el-button>
      </div>
      <div class="mastery-stats-row">
        <div class="mastery-stat-card mastery-total">
          <div class="mastery-stat-icon">
            <el-icon><Collection /></el-icon>
          </div>
          <div class="mastery-stat-info">
            <span class="mastery-stat-value">{{ masteryStats.totalTags }}</span>
            <span class="mastery-stat-label">知识点总数</span>
          </div>
        </div>
        <div class="mastery-stat-card mastery-good">
          <div class="mastery-stat-icon">
            <el-icon><CircleCheck /></el-icon>
          </div>
          <div class="mastery-stat-info">
            <span class="mastery-stat-value">{{ getMasteryCount('掌握') }}</span>
            <span class="mastery-stat-label">已掌握</span>
          </div>
        </div>
        <div class="mastery-stat-card mastery-mid">
          <div class="mastery-stat-icon">
            <el-icon><SemiSelect /></el-icon>
          </div>
          <div class="mastery-stat-info">
            <span class="mastery-stat-value">{{ getMasteryCount('熟悉') }}</span>
            <span class="mastery-stat-label">较熟悉</span>
          </div>
        </div>
        <div class="mastery-stat-card mastery-weak">
          <div class="mastery-stat-icon">
            <el-icon><WarningFilled /></el-icon>
          </div>
          <div class="mastery-stat-info">
            <span class="mastery-stat-value">{{ getMasteryCount('陌生') }}</span>
            <span class="mastery-stat-label">需加强</span>
          </div>
        </div>
      </div>
      <div class="mastery-detail-row">
        <el-card class="mastery-pie-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span class="header-title">
                <el-icon><PieChart /></el-icon>
                掌握度分布
              </span>
            </div>
          </template>
          <div ref="masteryPieRef" class="mastery-pie-container"></div>
        </el-card>
        <el-card class="weak-points-detail-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span class="header-title">
                <el-icon><Warning /></el-icon>
                薄弱知识点
              </span>
            </div>
          </template>
          <div class="weak-points-list" v-if="masteryStats.weakTags.length > 0">
            <div v-for="tag in masteryStats.weakTags" :key="tag.id" class="weak-point-item">
              <div class="weak-point-info">
                <el-tag :type="getTagTypeStyle(tag.type)" size="small">{{ getTagTypeName(tag.type) }}</el-tag>
                <span class="weak-point-name">{{ tag.name }}</span>
              </div>
              <el-button type="primary" size="small" @click="router.push('/practice')">
                去练习
              </el-button>
            </div>
          </div>
          <el-empty v-else description="暂无薄弱知识点，继续保持！" :image-size="60" />
        </el-card>
      </div>
    </div>

    <!-- 薄弱知识点统计表 -->
    <el-card class="analysis-card" shadow="hover">
      <template #header>
        <span>薄弱知识点</span>
      </template>
      <div v-loading="loading">
        <el-table :data="weakPoints" style="width: 100%">
          <el-table-column prop="id" label="序号" width="80" />
          <el-table-column prop="knowledge" label="知识点" />
          <el-table-column prop="masteryLevel" label="掌握程度" width="120">
            <template #default="scope">
              <el-tag 
                :type="getMasteryType(scope.row.masteryLevel)" 
                size="small"
              >
                {{ scope.row.masteryLevel }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="mistakeCount" label="错题数" width="100" />
          <el-table-column prop="accuracy" label="正确率" width="200">
            <template #default="scope">
              <div class="accuracy-cell">
                <el-progress 
                  :percentage="scope.row.accuracy" 
                  :color="getProgressColor(scope.row.accuracy)" 
                  :stroke-width="10" 
                  :show-text="false"
                />
                <span class="accuracy-text">{{ scope.row.accuracy }}%</span>
              </div>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-if="weakPoints.length === 0 && !loading" description="暂无薄弱知识点数据" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { mistakeApi, tagApi, learningApi, graphApi } from '@/api'
import { ElMessage } from 'element-plus'
import {
  Calendar, DocumentAdd, Select, CircleCheck, Aim,
  Share, Collection, SemiSelect, WarningFilled, Warning, PieChart, ArrowRight
} from '@element-plus/icons-vue'

const router = useRouter()
const loading = ref(false)
const weakPoints = ref([])
const dateRange = ref(null)
const filterType = ref('')
const filterReason = ref('')

// 题型筛选选项（内置 + 动态加载）
const questionTypeOptions = ref([
  { label: '单项选择', value: 'choice' },
  { label: '填空题', value: 'fill_blank' },
  { label: '翻译题', value: 'translation' },
  { label: '写作题', value: 'writing' },
  { label: '其他', value: 'other' }
])

// 错因筛选选项（内置 + 动态加载）
const errorReasonOptions = ref([
  { label: '粗心大意', value: '粗心大意' },
  { label: '概念混淆', value: '概念混淆' },
  { label: '知识遗忘', value: '知识遗忘' },
  { label: '理解偏差', value: '理解偏差' },
  { label: '审题不清', value: '审题不清' },
  { label: '时间不足', value: '时间不足' }
])

// 从后端加载题型标签作为补充
const loadQuestionTypes = async () => {
  try {
    const res = await tagApi.getTags({ type: 'question_type' })
    if (res?.success && res.tags?.length) {
      // 将后端标签合并到选项中（去重）
      const existingValues = new Set(questionTypeOptions.value.map(o => o.value))
      for (const tag of res.tags) {
        if (!existingValues.has(tag.name)) {
          questionTypeOptions.value.push({ label: tag.name, value: tag.name })
        }
      }
    }
  } catch (e) {
    // 静默失败，使用默认列表
  }
}

// 从后端加载错因标签作为补充
const loadErrorReasons = async () => {
  try {
    const res = await tagApi.getTags({ type: 'error_reason' })
    if (res?.success && res.tags?.length) {
      const existingValues = new Set(errorReasonOptions.value.map(o => o.value))
      for (const tag of res.tags) {
        if (!existingValues.has(tag.name)) {
          errorReasonOptions.value.push({ label: tag.name, value: tag.name })
        }
      }
    }
  } catch (e) {
    // 静默失败
  }
}

// 日期快捷选项
const dateShortcuts = [
  { text: '最近一周', value: () => { const e = new Date(); const s = new Date(); s.setDate(s.getDate() - 7); return [s, e] } },
  { text: '最近一个月', value: () => { const e = new Date(); const s = new Date(); s.setMonth(s.getMonth() - 1); return [s, e] } },
  { text: '最近三个月', value: () => { const e = new Date(); const s = new Date(); s.setMonth(s.getMonth() - 3); return [s, e] } },
]

// ECharts 实例引用
const difficultyChartRef = ref(null)
const typeChartRef = ref(null)
const trendChartRef = ref(null)
const errorReasonChartRef = ref(null)

let difficultyChart = null
let typeChart = null
let trendChart = null
let errorReasonChart = null

const buildErrorReasonFallback = async () => {
  const params = {
    page: 1,
    page_size: 500
  }
  if (dateRange.value) {
    params.start_date = dateRange.value[0]?.toISOString?.() || dateRange.value[0]
    params.end_date = dateRange.value[1]?.toISOString?.() || dateRange.value[1]
  }
  if (filterType.value) {
    params.question_type = filterType.value
  }

  const res = await mistakeApi.getMistakes(params)
  if (!res?.success || !Array.isArray(res.mistakes)) {
    return []
  }

  const counts = new Map()
  const validReasons = new Set(errorReasonOptions.value.map(item => item.value))
  res.mistakes.forEach((mistake) => {
    const tags = Array.isArray(mistake.error_reason_tags)
      ? mistake.error_reason_tags
      : Array.isArray(mistake.tags)
        ? mistake.tags.filter(tag => validReasons.has(tag))
        : []

    tags.forEach((tagName) => {
      counts.set(tagName, (counts.get(tagName) || 0) + 1)
    })
  })

  return Array.from(counts.entries())
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value || a.name.localeCompare(b.name, 'zh-CN'))
}

const handleFilterChange = () => {
  loadAnalysisData()
}

// 加载数据分析统计
const loadAnalysisData = async () => {
  loading.value = true
  try {
    const params = {}
    if (dateRange.value) {
      params.start_date = dateRange.value[0]?.toISOString?.() || dateRange.value[0]
      params.end_date = dateRange.value[1]?.toISOString?.() || dateRange.value[1]
    }
    if (filterType.value) {
      params.question_type = filterType.value
    }
    if (filterReason.value) {
      params.error_reason = filterReason.value
    }
    const res = await mistakeApi.getAnalysisStatistics(params)
    if (res && res.success && res.data) {
      const data = res.data
      let errorReasonDistribution = data.error_reason_distribution || []

      if (!filterReason.value && errorReasonDistribution.length === 0) {
        errorReasonDistribution = await buildErrorReasonFallback()
      }
      
      // 更新薄弱知识点表格
      weakPoints.value = data.weak_points || []
      
      // 等待 DOM 更新后渲染图表
      await nextTick()
      
      // 渲染图表
      renderDifficultyChart(data.difficulty_distribution || [])
      renderTypeChart(data.type_distribution || [])
      renderErrorReasonChart(errorReasonDistribution)
      renderTrendChart(data.trend_data || [])
    }
  } catch (error) {
    console.error('加载数据分析失败:', error)
    ElMessage.error('加载数据分析失败')
  } finally {
    loading.value = false
  }
}

// 渲染难度分布饼图
const renderDifficultyChart = (data) => {
  if (!difficultyChartRef.value) return
  
  if (difficultyChart) {
    difficultyChart.dispose()
  }
  
  difficultyChart = echarts.init(difficultyChartRef.value)
  
  const option = {
    tooltip: {
      trigger: 'item',
      confine: true,
      formatter: '{a} <br/>{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'horizontal',
      bottom: 0,
      left: 'center'
    },
    grid: { containLabel: true },
    series: [
      {
        name: '错题难度',
        type: 'pie',
        radius: ['35%', '60%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: false,
          position: 'center'
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 18,
            fontWeight: 'bold'
          }
        },
        labelLine: {
          show: false
        },
        data: data.length > 0 ? data : [{ value: 0, name: '暂无数据' }]
      }
    ]
  }
  
  difficultyChart.setOption(option)
}

// 渲染题型分布饼图
const renderTypeChart = (data) => {
  if (!typeChartRef.value) return
  
  if (typeChart) {
    typeChart.dispose()
  }
  
  typeChart = echarts.init(typeChartRef.value)
  
  const option = {
    tooltip: {
      trigger: 'item',
      confine: true,
      formatter: '{a} <br/>{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'horizontal',
      bottom: 0,
      left: 'center'
    },
    series: [
      {
        name: '题型分布',
        type: 'pie',
        radius: '50%',
        center: ['50%', '45%'],
        data: data.length > 0 ? data : [{ value: 0, name: '暂无数据' }],
        label: {
          show: false
        },
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        }
      }
    ]
  }
  
  typeChart.setOption(option)
}

// 渲染趋势折线图
const renderTrendChart = (data) => {
  if (!trendChartRef.value) return
  
  if (trendChart) {
    trendChart.dispose()
  }
  
  trendChart = echarts.init(trendChartRef.value)
  
  const dates = data.map(item => item.date)
  const counts = data.map(item => item.count)
  
  const option = {
    tooltip: {
      trigger: 'axis',
      confine: true,
      axisPointer: {
        type: 'cross'
      }
    },
    grid: {
      left: 10,
      right: 20,
      bottom: 10,
      top: 30,
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: {
        rotate: 45,
        interval: 4
      }
    },
    yAxis: {
      type: 'value',
      name: '错题数量'
    },
    series: [
      {
        name: '新增错题',
        type: 'line',
        smooth: true,
        data: counts,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.5)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.1)' }
          ])
        },
        lineStyle: {
          width: 2,
          color: '#409EFF'
        }
      }
    ]
  }
  
  trendChart.setOption(option)
}

// 渲染错因分布柱状图
const renderErrorReasonChart = (data) => {
  if (!errorReasonChartRef.value) return
  
  if (errorReasonChart) {
    errorReasonChart.dispose()
  }
  
  errorReasonChart = echarts.init(errorReasonChartRef.value)
  
  const names = data.map(item => item.name)
  const values = data.map(item => item.value)
  
  const option = {
    animation: false,
    tooltip: {
      trigger: 'axis',
      confine: true,
      axisPointer: { type: 'shadow' }
    },
    grid: {
      left: 36,
      right: 20,
      bottom: 56,
      top: 30,
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: names.length > 0 ? names : ['暂无数据'],
      boundaryGap: true,
      axisLine: {
        lineStyle: {
          color: '#dcdfe6'
        }
      },
      axisTick: {
        alignWithLabel: true
      },
      axisLabel: {
        rotate: names.length > 5 ? 30 : 0,
        interval: 0,
        overflow: 'truncate',
        width: 60,
        margin: 14,
        color: '#606266'
      }
    },
    yAxis: {
      type: 'value',
      name: '错题数',
      minInterval: 1,
      axisLine: {
        show: false
      },
      splitLine: {
        lineStyle: {
          color: '#ebeef5'
        }
      },
      axisLabel: {
        color: '#606266'
      }
    },
    series: [{
      name: '错因分布',
      type: 'bar',
      data: values.length > 0 ? values : [0],
      barWidth: names.length > 0 ? 32 : 40,
      barMinHeight: 2,
      itemStyle: {
        borderRadius: [4, 4, 0, 0],
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#E6A23C' },
          { offset: 1, color: '#F5DEB3' }
        ])
      },
      label: {
        show: values.length > 0,
        position: 'top',
        color: '#606266',
        fontSize: 12
      }
    }]
  }
  
  errorReasonChart.setOption(option)
  requestAnimationFrame(() => {
    errorReasonChart?.resize()
  })
}

const getProgressColor = (accuracy) => {
  if (accuracy < 60) return '#f56c6c'
  if (accuracy < 80) return '#e6a23c'
  return '#67c23a'
}

const getMasteryType = (level) => {
  const map = {
    '陌生': 'danger',
    '熟悉': 'warning',
    '掌握': 'success'
  }
  return map[level] || 'info'
}

// ========== 本周学习进度 ==========
const weeklyStats = reactive({
  newMistakes: 0,
  reviewedCount: 0,
  completionRate: 0,
  accuracy: 0,
  goalProgress: 0,
  weeklyGoal: 50
})

const currentWeekRange = computed(() => {
  const now = new Date()
  const dayOfWeek = now.getDay()
  const startOfWeek = new Date(now)
  startOfWeek.setDate(now.getDate() - (dayOfWeek === 0 ? 6 : dayOfWeek - 1))
  const endOfWeek = new Date(startOfWeek)
  endOfWeek.setDate(startOfWeek.getDate() + 6)
  const formatDate = (date) => `${date.getMonth() + 1}/${date.getDate()}`
  return `${formatDate(startOfWeek)} - ${formatDate(endOfWeek)}`
})

const loadWeeklyStatistics = async () => {
  try {
    const [statsRes, dashRes] = await Promise.all([
      learningApi.getStatistics({ days: 7 }),
      mistakeApi.getDashboardStatistics()
    ])
    if (statsRes?.success && statsRes.statistics) {
      const s = statsRes.statistics
      weeklyStats.reviewedCount = s.total_attempts || 0
      weeklyStats.accuracy = Math.round((s.accuracy || 0) * 100)
      weeklyStats.completionRate = weeklyStats.reviewedCount > 0
        ? Math.min(100, Math.round((weeklyStats.reviewedCount / weeklyStats.weeklyGoal) * 100))
        : 0
      weeklyStats.goalProgress = weeklyStats.completionRate
    }
    if (dashRes?.success && dashRes.statistics) {
      weeklyStats.newMistakes = dashRes.statistics.weekly_new_mistakes || 0
    }
  } catch (error) {
    console.error('获取本周学习统计失败:', error)
  }
}

// ========== 知识点掌握概览 ==========
const masteryPieRef = ref(null)
let masteryPieInstance = null

const masteryStats = reactive({
  totalTags: 0,
  masteryDistribution: [],
  weakTags: []
})

const getMasteryCount = (level) => {
  const item = masteryStats.masteryDistribution.find(d => d.level === level)
  return item?.count || 0
}

const tagTypeNames = {
  'knowledge_point': '知识点',
  'question_type': '题型',
  'error_reason': '错因',
  'custom': '自定义'
}
const getTagTypeName = (type) => tagTypeNames[type] || type || '未分类'
const getTagTypeStyle = (type) => {
  const map = { 'knowledge_point': 'primary', 'question_type': 'success', 'error_reason': 'danger', 'custom': 'info' }
  return map[type] || 'info'
}

const loadMasteryStats = async () => {
  try {
    const res = await graphApi.getStats()
    if (res?.success) {
      masteryStats.totalTags = res.statistics.total_tags || 0
      masteryStats.masteryDistribution = res.statistics.mastery_distribution || []
      masteryStats.weakTags = res.statistics.weak_tags || []
      await nextTick()
      renderMasteryPie()
    }
  } catch (error) {
    console.error('获取知识点统计失败:', error)
  }
}

const renderMasteryPie = () => {
  if (!masteryPieRef.value) return
  if (masteryPieInstance) masteryPieInstance.dispose()
  masteryPieInstance = echarts.init(masteryPieRef.value)

  const data = masteryStats.masteryDistribution.map(item => ({
    name: item.level,
    value: item.count,
    itemStyle: {
      color: item.level === '掌握' ? '#67C23A' : item.level === '熟悉' ? '#E6A23C' : '#F56C6C'
    }
  }))

  masteryPieInstance.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)', confine: true },
    legend: { orient: 'horizontal', bottom: 0, left: 'center' },
    series: [{
      type: 'pie',
      radius: ['35%', '60%'],
      center: ['50%', '45%'],
      avoidLabelOverlap: false,
      itemStyle: { borderRadius: 10, borderColor: '#fff', borderWidth: 2 },
      label: { show: true, formatter: '{b}\n{c}个' },
      emphasis: { label: { show: true, fontSize: 16, fontWeight: 'bold' } },
      data
    }]
  })
}

// 窗口大小改变时重新渲染图表
const handleResize = () => {
  difficultyChart?.resize()
  typeChart?.resize()
  trendChart?.resize()
  errorReasonChart?.resize()
  masteryPieInstance?.resize()
}

onMounted(() => {
  loadAnalysisData()
  loadQuestionTypes()
  loadErrorReasons()
  loadWeeklyStatistics()
  loadMasteryStats()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  difficultyChart?.dispose()
  typeChart?.dispose()
  trendChart?.dispose()
  errorReasonChart?.dispose()
  masteryPieInstance?.dispose()
})
</script>

<style scoped>
.analysis {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.analysis-card {
  border-radius: 12px;
}

/* 去掉 el-card 的默认 overflow: hidden，避免吞掉图表 tooltip */
.analysis-card :deep(.el-card__body) {
  overflow: visible;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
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

.filter-controls {
  display: flex;
  gap: 10px;
  align-items: center;
}

.charts-container {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}

.chart-card {
  border-radius: 12px;
  min-width: 0;          /* 防止 grid 子项溢出 */
  overflow: visible;      /* 允许 echarts tooltip 弹出 */
}

.chart-card :deep(.el-card__body) {
  overflow: visible;
  padding: 14px;
}

.chart-card.full-width {
  grid-column: 1 / -1;
}

.chart-wrapper {
  height: 300px;
  width: 100%;
}

.chart-wrapper.large {
  height: 400px;
}

.accuracy-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.accuracy-text {
  font-size: 14px;
  color: #606266;
  min-width: 45px;
}

/* 中等屏幕：两列 */
@media (max-width: 1200px) {
  .charts-container {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .chart-card.full-width {
    grid-column: 1 / -1;
  }
}

/* 小屏幕：单列 */
@media (max-width: 768px) {
  .charts-container {
    grid-template-columns: 1fr;
  }
  .filter-controls {
    flex-wrap: wrap;
  }
  .weekly-stats-grid {
    grid-template-columns: 1fr;
  }
  .mastery-stats-row {
    grid-template-columns: 1fr;
  }
}

/* 本周学习进度 */
.weekly-progress-content {
  padding: 8px 0;
}

.weekly-stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.weekly-stat-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  min-width: 0;
}

.weekly-stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  color: #fff;
}

.weekly-stat-icon.new-mistakes { background: linear-gradient(135deg, #409EFF, #66b1ff); }
.weekly-stat-icon.reviewed { background: linear-gradient(135deg, #67C23A, #85ce61); }
.weekly-stat-icon.completion { background: linear-gradient(135deg, #E6A23C, #ebb563); }
.weekly-stat-icon.accuracy { background: linear-gradient(135deg, #F56C6C, #f78989); }

.weekly-stat-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.weekly-stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #303133;
}

.weekly-stat-label {
  font-size: 13px;
  color: #909399;
}

.weekly-progress-bar {
  padding: 8px 0;
}

.progress-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  font-size: 14px;
  color: #606266;
}

.progress-percent {
  font-weight: 600;
  color: #303133;
}

.progress-hint {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
  text-align: right;
}

/* 知识点掌握概览 */
.mastery-overview-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.mastery-overview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.mastery-overview-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.mastery-stats-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.mastery-stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid #ebeef5;
  transition: box-shadow 0.2s;
}

.mastery-stat-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.mastery-stat-icon {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  flex-shrink: 0;
}

.mastery-total .mastery-stat-icon { background: #ecf5ff; color: #409eff; }
.mastery-good .mastery-stat-icon { background: #f0f9eb; color: #67c23a; }
.mastery-mid .mastery-stat-icon { background: #fdf6ec; color: #e6a23c; }
.mastery-weak .mastery-stat-icon { background: #fef0f0; color: #f56c6c; }

.mastery-stat-info {
  display: flex;
  flex-direction: column;
}

.mastery-stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
}

.mastery-stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 2px;
}

.mastery-detail-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr);
  gap: 16px;
}

.mastery-pie-card,
.weak-points-detail-card {
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.mastery-pie-container {
  height: 280px;
}

.weak-points-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.weak-point-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  border-radius: 8px;
  background: #fafafa;
  transition: background 0.2s;
}

.weak-point-item:hover {
  background: #f5f7fa;
}

.weak-point-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.weak-point-name {
  font-size: 14px;
  color: #303133;
}

/* 响应式补充 */
@media (max-width: 1200px) {
  .weekly-stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .mastery-stats-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .mastery-detail-row {
    grid-template-columns: 1fr;
  }
}
</style>