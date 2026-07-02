<template>
  <div class="practice-container">
    <el-card class="practice-card">
      <template #header>
        <div class="card-header">
          <h1>错题练习</h1>
        </div>
      </template>
      
      <!-- 练习设置 -->
      <div v-if="!practiceStarted && !practiceCompleted" class="practice-setup">
        <h2 class="section-title">
          <el-icon><Setting /></el-icon>
          练习设置
        </h2>
        <el-form
          :model="practiceForm"
          :rules="practiceRules"
          ref="practiceFormRef"
          label-width="120px"
        >
          <el-form-item label="题目数量" prop="questionCount">
            <el-slider
              v-model="practiceForm.questionCount"
              :min="5"
              :max="50"
              :step="5"
              :marks="{
                5: '5',
                10: '10',
                20: '20',
                30: '30',
                50: '50'
              }"
            />
          </el-form-item>
          <el-form-item label="标签筛选" prop="category">
            <el-select
              v-model="practiceForm.category"
              placeholder="选择标签"
              clearable
            >
              <el-option
                v-for="tag in availableTags"
                :key="tag.id"
                :label="tag.name"
                :value="tag.name"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="难度范围" prop="difficultyRange">
            <el-slider
              v-model="practiceForm.difficultyRange"
              range
              :min="1"
              :max="5"
              :marks="{
                1: '简单',
                3: '中等',
                5: '困难'
              }"
            />
            <div class="slider-value">
              {{ difficultyLevels[practiceForm.difficultyRange[0] - 1]?.label }} - 
              {{ difficultyLevels[practiceForm.difficultyRange[1] - 1]?.label }}
            </div>
          </el-form-item>
          <el-form-item>
            <el-button
              type="primary"
              class="start-btn"
              :loading="loading"
              @click="handleStartPractice"
              icon="Start"
            >
              开始练习
            </el-button>
          </el-form-item>
        </el-form>
      </div>
      
      <!-- 练习进行中 -->
      <div v-else-if="practiceStarted && !practiceCompleted" class="practice-progress">
        <!-- 进度条 -->
        <div class="progress-section">
          <el-progress
            :percentage="progressPercentage"
            :format="progressFormat"
            :stroke-width="15"
            :color="progressColor"
          />
          <div class="progress-info">
            <span>第 {{ currentIndex + 1 }} / {{ practiceItems.length }} 题</span>
            <span>用时: {{ formatTime(elapsedTime) }}</span>
          </div>
        </div>
        
        <!-- 题目展示 -->
        <div class="question-section">
          <el-card shadow="hover" class="question-card">
            <template #header>
              <div class="question-header">
                <h3>题目</h3>
                <el-tag
                  :type="getDifficultyType(currentMistake?.difficulty)"
                  size="small"
                >
                  {{ getDifficultyLabel(currentMistake?.difficulty) }}
                </el-tag>
              </div>
            </template>
            <div class="question-content">
              <p>{{ currentMistake?.question }}</p>
              <img
                v-if="currentMistake?.image_path"
                :src="getImageUrl(currentMistake.image_path)"
                alt="题目图片"
                class="question-image"
                @click="previewImage(currentMistake.image_path)"
              />
              <div v-else class="question-image-placeholder">暂无相关图片</div>
            </div>
          </el-card>
          
          <!-- 答案提交 -->
          <div class="answer-section">
            <el-card shadow="hover" class="answer-card">
              <template #header>
                <h3>你的答案</h3>
              </template>
              <el-form
                :model="answerForm"
                :rules="answerRules"
                ref="answerFormRef"
                label-width="80px"
              >
                <el-form-item label="答案" prop="answer">
                  <el-input
                    v-model="answerForm.answer"
                    type="textarea"
                    rows="4"
                    placeholder="请输入你的答案..."
                  />
                </el-form-item>
                <el-form-item>
                  <el-button
                    type="primary"
                    @click="handleSubmitAnswer"
                    :loading="submitting"
                    icon="Check"
                  >
                    提交答案
                  </el-button>
                  <el-button
                    @click="handleSkipQuestion"
                    icon="ArrowRight"
                    style="margin-left: 10px"
                  >
                    跳过
                  </el-button>
                </el-form-item>
              </el-form>
            </el-card>
          </div>
          
          <!-- 答案反馈 -->
          <div v-if="showResult" class="result-section">
            <el-card
              :class="['result-card', isCorrect ? 'correct' : 'incorrect']"
              shadow="hover"
            >
              <template #header>
                <h3>{{ isCorrect ? '回答正确！' : '回答错误' }}</h3>
              </template>
              <div class="result-content">
                <el-descriptions :column="1" border>
                  <el-descriptions-item label="你的答案">
                    {{ answerForm.answer }}
                  </el-descriptions-item>
                  <el-descriptions-item label="正确答案">
                    {{ currentMistake?.answer || currentMistake?.correct_answer }}
                  </el-descriptions-item>
                  <el-descriptions-item label="解析">
                    {{ currentMistake?.analysis || '暂无解析' }}
                  </el-descriptions-item>
                </el-descriptions>
                
                <!-- 主观题自评功能 -->
                <div class="self-assessment-section">
                  <div class="assessment-label">
                    <el-icon><Star /></el-icon>
                    <span>主观题自评（如果你认为系统判断不准确，可以自我评分）：</span>
                  </div>
                  <div class="assessment-buttons">
                    <el-button 
                      type="success" 
                      :plain="!selfAssessCorrect"
                      @click="handleSelfAssess(true)"
                      :disabled="selfAssessed"
                    >
                      <el-icon><CircleCheck /></el-icon>
                      我答对了
                    </el-button>
                    <el-button 
                      type="danger" 
                      :plain="selfAssessCorrect !== false"
                      @click="handleSelfAssess(false)"
                      :disabled="selfAssessed"
                    >
                      <el-icon><CircleClose /></el-icon>
                      我答错了
                    </el-button>
                  </div>
                  <el-tag v-if="selfAssessed" type="info" size="small" style="margin-top: 8px;">
                    已更新评分，掌握度已重新计算
                  </el-tag>
                </div>
                
                <el-button
                  type="primary"
                  @click="handleNextQuestion"
                  class="next-btn"
                  icon="ArrowRight"
                >
                  下一题
                </el-button>
              </div>
            </el-card>
          </div>
        </div>
      </div>
      
      <!-- 练习完成 -->
      <div v-else-if="practiceCompleted" class="practice-complete">
        <el-card shadow="hover" class="complete-card">
          <template #header>
            <h3>练习完成！</h3>
          </template>
          <div class="complete-content">
            <div class="stats-grid">
              <el-card shadow="hover" class="stat-card">
                <div class="stat-item">
                  <div class="stat-label">总题目数</div>
                  <div class="stat-value">{{ practiceItems.length }}</div>
                </div>
              </el-card>
              <el-card shadow="hover" class="stat-card">
                <div class="stat-item">
                  <div class="stat-label">正确数</div>
                  <div class="stat-value correct">{{ correctCount }}</div>
                </div>
              </el-card>
              <el-card shadow="hover" class="stat-card">
                <div class="stat-item">
                  <div class="stat-label">错误数</div>
                  <div class="stat-value incorrect">{{ incorrectCount }}</div>
                </div>
              </el-card>
              <el-card shadow="hover" class="stat-card">
                <div class="stat-item">
                  <div class="stat-label">正确率</div>
                  <div class="stat-value">{{ accuracyRate }}%</div>
                </div>
              </el-card>
            </div>
            <div class="complete-info">
              <p>用时: {{ formatTime(totalTime) }}</p>
              <p>平均每题用时: {{ formatTime(averageTimePerQuestion) }}</p>
            </div>
            <div class="complete-actions">
              <el-button
                type="primary"
                @click="handleRestartPractice"
                icon="Refresh"
              >
                重新练习
              </el-button>
              <el-button
                @click="handleBackToSetup"
                icon="ArrowLeft"
                style="margin-left: 10px"
              >
                返回设置
              </el-button>
              <el-button
                type="success"
                @click="handleViewMistakes"
                icon="Document"
                style="margin-left: 10px"
              >
                查看错题
              </el-button>
              <el-button
                type="info"
                @click="router.push('/practice-history')"
                icon="Timer"
                style="margin-left: 10px"
              >
                练习历史
              </el-button>
            </div>
          </div>
        </el-card>
      </div>
    </el-card>
    
    <!-- 图片预览 -->
    <el-image-viewer
      v-if="previewVisible"
      :url-list="[previewImageUrl]"
      @close="previewVisible = false"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Star, CircleCheck, CircleClose } from '@element-plus/icons-vue'
import { recommendApi, learningApi, tagApi, mistakeApi } from '@/api'

const router = useRouter()
const route = useRoute()
const practiceFormRef = ref(null)
const answerFormRef = ref(null)
const loading = ref(false)
const submitting = ref(false)
const practiceStarted = ref(false)
const practiceCompleted = ref(false)
const showResult = ref(false)
const isCorrect = ref(false)
const currentIndex = ref(0)
const elapsedTime = ref(0)
const totalTime = ref(0)
const timer = ref(null)
const previewVisible = ref(false)
const previewImageUrl = ref('')

// API基础URL
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000'

// 获取图片完整URL
const getImageUrl = (imagePath) => {
  if (!imagePath) return ''
  if (imagePath.startsWith('http')) return imagePath
  return `${API_BASE_URL}${imagePath}`
}

// 练习场次相关
const currentSessionId = ref(null)

// 主观题自评相关
const selfAssessed = ref(false)
const selfAssessCorrect = ref(null)

const availableTags = ref([])
const difficultyLevels = [
  { value: 1, label: '简单' },
  { value: 2, label: '较简单' },
  { value: 3, label: '中等' },
  { value: 4, label: '较难' },
  { value: 5, label: '困难' }
]

const practiceForm = reactive({
  questionCount: 10,
  category: '',
  difficultyRange: [1, 5]
})

const answerForm = reactive({
  answer: ''
})

const practiceRules = {
  questionCount: [
    { required: true, message: '请选择题目数量', trigger: 'change' }
  ]
}

const answerRules = {
  answer: [
    { required: true, message: '请输入答案', trigger: 'blur' }
  ]
}

const practiceItems = ref([])
const correctCount = ref(0)
const incorrectCount = ref(0)

// 计算属性
const currentMistake = computed(() => {
  return practiceItems.value[currentIndex.value] || null
})

const progressPercentage = computed(() => {
  if (practiceItems.value.length === 0) return 0
  return ((currentIndex.value) / practiceItems.value.length) * 100
})

const progressColor = computed(() => {
  const percentage = progressPercentage.value
  if (percentage < 30) return '#67c23a'
  if (percentage < 70) return '#e6a23c'
  return '#f56c6c'
})

const progressFormat = (percentage) => {
  return `${Math.round(percentage)}%`
}

const accuracyRate = computed(() => {
  if (practiceItems.value.length === 0) return 0
  return Math.round((correctCount.value / practiceItems.value.length) * 100)
})

const averageTimePerQuestion = computed(() => {
  if (practiceItems.value.length === 0) return 0
  return Math.round(totalTime.value / practiceItems.value.length)
})

// 方法
const handleStartPractice = async () => {
  if (!practiceFormRef.value) return
  
  try {
    await practiceFormRef.value.validate()
    loading.value = true
    
    // 获取推荐题目
    const params = { count: practiceForm.questionCount }
    if (practiceForm.category) {
      params.category = practiceForm.category
    }
    // 仅在用户缩小了难度范围时才传参，避免过滤掉 difficulty 为空的题目
    if (practiceForm.difficultyRange[0] > 1) {
      params.min_difficulty = practiceForm.difficultyRange[0]
    }
    if (practiceForm.difficultyRange[1] < 5) {
      params.max_difficulty = practiceForm.difficultyRange[1]
    }
    const response = await recommendApi.getList(params)
    
    if (response.success) {
      practiceItems.value = response.recommendations || []
      if (practiceItems.value.length === 0) {
        ElMessage.warning('暂无推荐题目，请调整筛选条件')
        return
      }
      if (practiceItems.value.length < practiceForm.questionCount) {
        ElMessage.info(`符合条件的题目只有 ${practiceItems.value.length} 道，已全部加载`)
      }
      practiceStarted.value = true
      practiceCompleted.value = false
      showResult.value = false
      currentIndex.value = 0
      correctCount.value = 0
      incorrectCount.value = 0
      elapsedTime.value = 0
      totalTime.value = 0
      
      // 创建练习场次
      try {
        const sessionRes = await learningApi.createSession({
          title: practiceForm.category
            ? `${practiceForm.category}专项练习`
            : null,
          practice_type: 'custom',
          total_count: practiceItems.value.length
        })
        if (sessionRes.success) {
          currentSessionId.value = sessionRes.session.id
        }
      } catch (e) {
        console.error('创建练习场次失败:', e)
      }
      
      // 开始计时
      startTimer()
    }
  } catch (error) {
    console.error('开始练习失败:', error)
    ElMessage.error('开始练习失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

const handleSubmitAnswer = async () => {
  if (!answerFormRef.value) return
  
  try {
    await answerFormRef.value.validate()
    submitting.value = true
    
    // 检查答案（兼容 answer 和 correct_answer 字段）
    const correctAnswer = (currentMistake.value?.answer || currentMistake.value?.correct_answer || '').trim()
    isCorrect.value = answerForm.answer.trim() === correctAnswer
    
    // 记录学习活动
    try {
      await learningApi.record({
        mistake_id: currentMistake.value?.id,
        is_correct: isCorrect.value,
        user_answer: answerForm.answer,
        time_spent: elapsedTime.value,
        session_id: currentSessionId.value
      })
    } catch (error) {
      console.error('记录学习活动失败:', error)
    }
    
    // 更新统计
    if (isCorrect.value) {
      correctCount.value++
    } else {
      incorrectCount.value++
    }
    
    showResult.value = true
  } catch (error) {
    console.error('提交答案失败:', error)
    ElMessage.error('提交答案失败，请稍后重试')
  } finally {
    submitting.value = false
  }
}

// 主观题自评处理
const handleSelfAssess = async (isCorrectAssessment) => {
  selfAssessCorrect.value = isCorrectAssessment
  
  // 如果自评结果与系统判断不同，需要更新统计和掌握度
  if (isCorrectAssessment !== isCorrect.value) {
    // 调整统计
    if (isCorrectAssessment) {
      correctCount.value++
      incorrectCount.value--
    } else {
      correctCount.value--
      incorrectCount.value++
    }
    
    // 重新记录学习活动，使用自评结果
    try {
      await learningApi.record({
        mistake_id: currentMistake.value?.id,
        is_correct: isCorrectAssessment,
        user_answer: answerForm.answer,
        time_spent: elapsedTime.value,
        session_id: currentSessionId.value
      })
      ElMessage.success('自评已更新，掌握度已重新计算')
    } catch (error) {
      console.error('更新自评失败:', error)
    }
  }
  
  selfAssessed.value = true
  isCorrect.value = isCorrectAssessment
}

const handleSkipQuestion = () => {
  // 跳过题目，直接进入下一题
  incorrectCount.value++
  handleNextQuestion()
}

const handleNextQuestion = async () => {
  currentIndex.value++
  answerForm.answer = ''
  showResult.value = false
  elapsedTime.value = 0
  
  // 重置自评状态
  selfAssessed.value = false
  selfAssessCorrect.value = null
  
  // 检查是否完成练习
  if (currentIndex.value >= practiceItems.value.length) {
    practiceCompleted.value = true
    practiceStarted.value = false
    stopTimer()
    // 完成练习场次
    if (currentSessionId.value) {
      try {
        await learningApi.completeSession(currentSessionId.value, {
          correct_count: correctCount.value,
          total_time_spent: totalTime.value
        })
      } catch (e) {
        console.error('完成练习场次失败:', e)
      }
    }
  } else {
    // 重置计时
    elapsedTime.value = 0
  }
}

const handleRestartPractice = () => {
  // 重新开始练习，使用相同的设置
  handleStartPractice()
}

const handleBackToSetup = () => {
  // 返回练习设置
  practiceCompleted.value = false
  practiceStarted.value = false
  practiceItems.value = []
  currentSessionId.value = null
}

const handleViewMistakes = () => {
  // 跳转到错题管理页面
  router.push('/mistakes')
}

const startTimer = () => {
  // 清除之前的计时器
  if (timer.value) {
    clearInterval(timer.value)
  }
  
  // 开始新的计时器
  timer.value = setInterval(() => {
    elapsedTime.value++
    totalTime.value++
  }, 1000)
}

const stopTimer = () => {
  if (timer.value) {
    clearInterval(timer.value)
    timer.value = null
  }
}

const formatTime = (seconds) => {
  const mins = Math.floor(seconds / 60)
  const secs = seconds % 60
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
}

const getDifficultyType = (difficulty) => {
  switch (difficulty) {
    case 1:
    case 2:
      return 'success'
    case 3:
      return 'warning'
    case 4:
    case 5:
      return 'danger'
    default:
      return 'info'
  }
}

const getDifficultyLabel = (difficulty) => {
  const level = difficultyLevels.find(item => item.value === difficulty)
  return level ? level.label : difficulty
}

const previewImage = (imagePath) => {
  previewImageUrl.value = getImageUrl(imagePath)
  previewVisible.value = true
}

// 加载标签列表
const loadTags = async () => {
  try {
    const res = await tagApi.getTags({ user_only: true })
    if (res && res.success) {
      availableTags.value = res.tags || []
    }
  } catch (error) {
    console.error('加载标签失败:', error)
  }
}

// 从推荐列表直接开始练习（通过 query 参数传入题目IDs）
const startFromRecommended = async (idsStr, startFromId) => {
  try {
    loading.value = true
    const ids = idsStr.split(',').map(id => parseInt(id)).filter(id => !isNaN(id))
    if (ids.length === 0) return
    
    // 并行获取所有推荐错题详情
    const results = await Promise.all(ids.map(id => mistakeApi.getMistake(id)))
    const items = results
      .filter(res => res?.success && res.mistake)
      .map(res => ({
        id: res.mistake.id,
        question: res.mistake.question,
        answer: res.mistake.correct_answer,
        correct_answer: res.mistake.correct_answer,
        analysis: res.mistake.analysis,
        difficulty: res.mistake.difficulty,
        image_path: res.mistake.image_path,
        tags: res.mistake.tags || []
      }))
    
    if (items.length === 0) {
      ElMessage.warning('推荐题目加载失败，请重试')
      return
    }
    
    // 如果指定了起始题目，调整顺序
    if (startFromId) {
      const startIdx = items.findIndex(m => m.id === parseInt(startFromId))
      if (startIdx > 0) {
        const reordered = [...items.slice(startIdx), ...items.slice(0, startIdx)]
        practiceItems.value = reordered
      } else {
        practiceItems.value = items
      }
    } else {
      practiceItems.value = items
    }
    
    practiceStarted.value = true
    practiceCompleted.value = false
    showResult.value = false
    currentIndex.value = 0
    correctCount.value = 0
    incorrectCount.value = 0
    elapsedTime.value = 0
    totalTime.value = 0
    
    // 创建练习场次（来自仪表盘推荐）
    try {
      const sessionRes = await learningApi.createSession({
        title: '推荐练习',
        practice_type: 'daily',
        total_count: practiceItems.value.length
      })
      if (sessionRes.success) {
        currentSessionId.value = sessionRes.session.id
      }
    } catch (e) {
      console.error('创建练习场次失败:', e)
    }
    
    startTimer()
  } catch (error) {
    console.error('加载推荐题目失败:', error)
    ElMessage.error('加载推荐题目失败')
  } finally {
    loading.value = false
  }
}

// 生命周期钩子
onMounted(() => {
  loadTags()
  
  // 检查是否从仪表盘推荐练习跳转过来
  const recommendedIds = route.query.recommended_ids
  if (recommendedIds) {
    startFromRecommended(recommendedIds, route.query.start_from)
  }
})

onBeforeUnmount(() => {
  // 清理计时器
  stopTimer()
})
</script>

<style lang="scss" scoped>
.practice-container {
  padding: 20px;
}

.practice-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  
  h1 {
    font-size: 20px;
    font-weight: 600;
    margin: 0;
  }
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 20px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.practice-setup {
  padding: 20px;
}

.slider-value {
  text-align: center;
  margin-top: 10px;
  font-size: 14px;
  color: #606266;
}

.start-btn {
  width: 200px;
  height: 40px;
}

.progress-section {
  margin-bottom: 30px;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  margin-top: 10px;
  font-size: 14px;
  color: #606266;
}

.question-section {
  margin-bottom: 30px;
}

.question-card {
  margin-bottom: 20px;
}

.question-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.question-content {
  margin-top: 10px;
  
  p {
    line-height: 1.6;
    margin-bottom: 15px;
  }
  
  img {
    max-width: 100%;
    max-height: 300px;
    border-radius: 4px;
    cursor: pointer;
    transition: transform 0.3s;
    
    &:hover {
      transform: scale(1.02);
    }
  }

  .question-image-placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    height: 160px;
    border-radius: 6px;
    border: 1px dashed #dcdfe6;
    background: rgba(245, 247, 250, 0.8);
    color: #909399;
    font-size: 13px;
    letter-spacing: 1px;
    opacity: 0.6;
  }
}

.answer-section {
  margin-bottom: 20px;
}

.answer-card {
  margin-bottom: 20px;
}

.result-section {
  margin-top: 20px;
}

.result-card {
  margin-top: 20px;
  
  &.correct {
    border-top: 4px solid #67c23a;
  }
  
  &.incorrect {
    border-top: 4px solid #f56c6c;
  }
}

.next-btn {
  margin-top: 20px;
  float: right;
}

/* 主观题自评样式 */
.self-assessment-section {
  margin-top: 20px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  border-left: 4px solid #409EFF;
}

.assessment-label {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-size: 14px;
  color: #606266;
}

.assessment-label .el-icon {
  color: #E6A23C;
}

.assessment-buttons {
  display: flex;
  gap: 12px;
}

.complete-card {
  margin-top: 20px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
}

.stat-card {
  transition: transform 0.3s;
  
  &:hover {
    transform: translateY(-5px);
  }
}

.stat-item {
  text-align: center;
}

.stat-label {
  font-size: 14px;
  color: #606266;
  margin-bottom: 10px;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
  color: #409eff;
  
  &.correct {
    color: #67c23a;
  }
  
  &.incorrect {
    color: #f56c6c;
  }
}

.complete-info {
  margin-bottom: 30px;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 4px;
  
  p {
    margin: 5px 0;
    font-size: 14px;
    color: #606266;
  }
}

.complete-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

@media (max-width: 768px) {
  .practice-container {
    padding: 10px;
  }
  
  .practice-setup {
    padding: 10px;
  }
  
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  
  .complete-actions {
    flex-direction: column;
  }
}
</style>