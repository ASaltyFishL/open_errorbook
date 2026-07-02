<template>
  <div class="practice-history">
    <el-card class="history-card" shadow="never">
      <template #header>
        <div class="card-header">
          <h1>练习历史</h1>
          <el-button @click="router.push('/practice')" type="primary" round>
            <el-icon><EditPen /></el-icon>
            开始新练习
          </el-button>
        </div>
      </template>

      <!-- 筛选 -->
      <div class="filter-bar">
        <el-select v-model="filterStatus" placeholder="状态" clearable @change="loadSessions">
          <el-option label="已完成" value="completed" />
          <el-option label="进行中" value="in_progress" />
          <el-option label="已放弃" value="abandoned" />
        </el-select>
      </div>

      <!-- 列表 -->
      <div v-loading="loading" class="session-list">
        <div
          v-for="session in sessions"
          :key="session.id"
          class="session-row"
          :class="{ active: expandedId === session.id }"
          @click="toggleExpand(session.id)"
        >
          <div class="session-summary">
            <div class="summary-left">
              <span class="type-badge" :class="`badge-${session.practice_type}`">
                {{ typeMap[session.practice_type] || '练习' }}
              </span>
              <div class="summary-info">
                <h3>{{ session.title }}</h3>
                <span class="meta-time">{{ formatDate(session.start_time) }}</span>
              </div>
            </div>
            <div class="summary-right">
              <div class="summary-stats">
                <span class="stat-count">{{ session.total_count }} 题</span>
                <span class="stat-accuracy" :class="accClass(session.accuracy)">{{ session.accuracy }}%</span>
                <span class="stat-correct">{{ session.correct_count }}/{{ session.total_count }} 对</span>
              </div>
              <el-tag
                :type="statusTag(session.status).type"
                size="small"
              >{{ statusTag(session.status).label }}</el-tag>
              <el-icon class="expand-arrow" :class="{ rotated: expandedId === session.id }"><ArrowDown /></el-icon>
            </div>
          </div>

          <!-- 展开详情 -->
          <transition name="slide">
            <div v-if="expandedId === session.id" class="session-detail" @click.stop>
              <div v-if="detailLoading" class="detail-loading">
                <el-skeleton :rows="3" animated />
              </div>
              <template v-else-if="sessionDetail">
                <div class="detail-header">
                  <span v-if="sessionDetail.total_time_spent">
                    总用时 {{ formatSeconds(sessionDetail.total_time_spent) }}
                  </span>
                  <span v-if="sessionDetail.end_time">
                    结束于 {{ formatDate(sessionDetail.end_time) }}
                  </span>
                </div>
                <div class="record-list">
                  <div
                    v-for="(rec, idx) in sessionDetail.records"
                    :key="rec.id"
                    class="record-item"
                    :class="{ correct: rec.is_correct, wrong: !rec.is_correct }"
                  >
                    <span class="rec-index">#{{ idx + 1 }}</span>
                    <div class="rec-content">
                      <p class="rec-question">{{ rec.question }}</p>
                      <div class="rec-answers">
                        <span class="your-answer">你的答案: {{ rec.user_answer || '—' }}</span>
                        <span class="correct-answer">正确答案: {{ rec.correct_answer || '—' }}</span>
                      </div>
                      <p v-if="rec.analysis && !rec.is_correct" class="rec-analysis">
                        解析: {{ rec.analysis }}
                      </p>
                    </div>
                    <div class="rec-result">
                      <el-icon v-if="rec.is_correct" class="icon-correct"><CircleCheck /></el-icon>
                      <el-icon v-else class="icon-wrong"><CircleClose /></el-icon>
                      <span v-if="rec.time_spent" class="rec-time">{{ rec.time_spent }}s</span>
                    </div>
                  </div>
                </div>
              </template>
            </div>
          </transition>
        </div>

        <el-empty v-if="!loading && sessions.length === 0" description="暂无练习记录" />
      </div>

      <!-- 分页 -->
      <div class="pagination-wrap" v-if="total > pageSize">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          @current-change="loadSessions"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { learningApi } from '@/api'
import { EditPen, ArrowDown, CircleCheck, CircleClose } from '@element-plus/icons-vue'
import { formatDate } from '@/utils/date'

const router = useRouter()
const route = useRoute()

const loading = ref(false)
const sessions = ref([])
const page = ref(1)
const pageSize = 10
const total = ref(0)
const filterStatus = ref('')

const expandedId = ref(null)
const detailLoading = ref(false)
const sessionDetail = ref(null)

const typeMap = {
  daily: '每日推荐',
  review: '复习',
  weakness: '薄弱点',
  custom: '自定义'
}

const statusTag = (status) => {
  const map = {
    completed: { type: 'success', label: '已完成' },
    in_progress: { type: 'warning', label: '进行中' },
    abandoned: { type: 'info', label: '已放弃' }
  }
  return map[status] || { type: 'info', label: status }
}

const accClass = (acc) => {
  if (acc >= 80) return 'acc-high'
  if (acc >= 50) return 'acc-mid'
  return 'acc-low'
}

// formatDate imported from @/utils/date

const formatSeconds = (s) => {
  if (!s) return ''
  const m = Math.floor(s / 60)
  const sec = s % 60
  return m > 0 ? `${m}分${sec}秒` : `${sec}秒`
}

const loadSessions = async () => {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize }
    if (filterStatus.value) params.status = filterStatus.value
    const res = await learningApi.getSessions(params)
    if (res && res.success) {
      sessions.value = res.items || []
      total.value = res.total || 0
    }
  } catch (e) {
    console.error('加载练习历史失败:', e)
  } finally {
    loading.value = false
  }
}

const toggleExpand = async (id) => {
  if (expandedId.value === id) {
    expandedId.value = null
    sessionDetail.value = null
    return
  }
  expandedId.value = id
  sessionDetail.value = null
  detailLoading.value = true
  try {
    const res = await learningApi.getSessionDetail(id)
    if (res && res.success) {
      sessionDetail.value = res.session
    }
  } catch (e) {
    console.error('加载练习详情失败:', e)
  } finally {
    detailLoading.value = false
  }
}

onMounted(() => {
  loadSessions()
  // 如果有 query 参数直接展开某个 session
  const sid = route.query.session
  if (sid) {
    expandedId.value = parseInt(sid)
    toggleExpand(parseInt(sid))
  }
})
</script>

<style scoped>
.practice-history {
  padding: 20px;
}

.history-card {
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}

.filter-bar {
  margin-bottom: 16px;
}

/* session row */
.session-row {
  border: 1px solid #ebeef5;
  border-radius: 10px;
  margin-bottom: 12px;
  overflow: hidden;
  transition: box-shadow 0.25s cubic-bezier(.4,0,.2,1);
  cursor: pointer;
}

.session-row:hover {
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}

.session-row.active {
  border-color: #409eff;
}

.session-summary {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
}

.summary-left {
  display: flex;
  align-items: center;
  gap: 14px;
}

.type-badge {
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 6px;
  color: #fff;
  white-space: nowrap;
  font-weight: 500;
}

.badge-daily { background: #409eff; }
.badge-review { background: #67c23a; }
.badge-weakness { background: #e6a23c; }
.badge-custom { background: #909399; }

.summary-info h3 {
  margin: 0 0 4px 0;
  font-size: 15px;
  color: #303133;
}

.meta-time {
  font-size: 12px;
  color: #909399;
}

.summary-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.summary-stats {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
}

.stat-count { color: #606266; }
.stat-correct { color: #909399; }
.stat-accuracy { font-weight: 700; font-size: 15px; }

.acc-high { color: #67c23a; }
.acc-mid { color: #e6a23c; }
.acc-low { color: #f56c6c; }

.expand-arrow {
  transition: transform 0.25s;
  color: #909399;
}
.expand-arrow.rotated {
  transform: rotate(180deg);
}

/* detail */
.session-detail {
  padding: 0 20px 20px;
  border-top: 1px solid #f0f0f0;
}

.detail-header {
  display: flex;
  gap: 20px;
  padding: 12px 0;
  font-size: 13px;
  color: #909399;
}

.record-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.record-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 14px;
  border-radius: 8px;
  background: #fafafa;
}

.record-item.correct {
  border-left: 3px solid #67c23a;
}

.record-item.wrong {
  border-left: 3px solid #f56c6c;
}

.rec-index {
  font-weight: 700;
  font-size: 13px;
  color: #909399;
  padding-top: 2px;
}

.rec-content {
  flex: 1;
}

.rec-question {
  margin: 0 0 6px 0;
  font-size: 14px;
  color: #303133;
  line-height: 1.5;
}

.rec-answers {
  display: flex;
  gap: 20px;
  font-size: 13px;
  color: #606266;
  flex-wrap: wrap;
}

.your-answer {
  color: #409eff;
}

.correct-answer {
  color: #67c23a;
}

.rec-analysis {
  margin: 6px 0 0;
  font-size: 13px;
  color: #909399;
  line-height: 1.5;
}

.rec-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.icon-correct { color: #67c23a; font-size: 20px; }
.icon-wrong { color: #f56c6c; font-size: 20px; }
.rec-time { font-size: 11px; color: #c0c4cc; }

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

/* transition */
.slide-enter-active, .slide-leave-active {
  transition: max-height 0.3s cubic-bezier(.4,0,.2,1), opacity 0.3s;
  overflow: hidden;
}
.slide-enter-from, .slide-leave-to {
  max-height: 0;
  opacity: 0;
}
.slide-enter-to, .slide-leave-from {
  max-height: 1000px;
  opacity: 1;
}

@media (max-width: 768px) {
  .session-summary {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  .summary-right {
    width: 100%;
    justify-content: space-between;
  }
  .rec-answers {
    flex-direction: column;
    gap: 4px;
  }
}
</style>
