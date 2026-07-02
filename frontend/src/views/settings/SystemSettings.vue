<template>
  <div class="system-settings-container">
    <h2>系统配置</h2>
    <p>调整推荐算法权重</p>
    
    <el-card>
      <template #header>
        <div class="card-header">
          <h3>推荐算法权重</h3>
        </div>
      </template>
      <el-form :model="weightsForm" label-width="140px" v-loading="loading">
        <el-form-item label="知识频率权重">
          <el-slider v-model="weightsForm.frequency" :min="0" :max="1" :step="0.05" show-input />
        </el-form-item>
        <el-form-item label="难度权重">
          <el-slider v-model="weightsForm.difficulty" :min="0" :max="1" :step="0.05" show-input />
        </el-form-item>
        <el-form-item label="复习间隔权重">
          <el-slider v-model="weightsForm.interval" :min="0" :max="1" :step="0.05" show-input />
        </el-form-item>
        <el-form-item label="重复度权重">
          <el-slider v-model="weightsForm.repetition" :min="0" :max="1" :step="0.05" show-input />
        </el-form-item>
        <el-form-item label="掌握度权重">
          <el-slider v-model="weightsForm.mastery" :min="0" :max="1" :step="0.05" show-input />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSave" :loading="saving">保存配置</el-button>
          <el-button @click="loadWeights">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { configApi } from '@/api'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const saving = ref(false)

const weightsForm = reactive({
  frequency: 0.25,
  difficulty: 0.25,
  interval: 0.2,
  repetition: 0.15,
  mastery: 0.15
})

const loadWeights = async () => {
  loading.value = true
  try {
    const res = await configApi.getWeights()
    if (res?.success && res.weights) {
      weightsForm.frequency = res.weights.knowledge_frequency ?? 0.25
      weightsForm.difficulty = res.weights.error_severity ?? 0.2
      weightsForm.interval = res.weights.review_interval ?? 0.25
      weightsForm.repetition = res.weights.question_repetition ?? 0.15
      weightsForm.mastery = res.weights.mastery_level ?? 0.15
    }
  } catch {
    // use defaults
  } finally {
    loading.value = false
  }
}

const handleSave = async () => {
  saving.value = true
  try {
    const payload = {
      knowledge_frequency: weightsForm.frequency,
      error_severity: weightsForm.difficulty,
      review_interval: weightsForm.interval,
      question_repetition: weightsForm.repetition,
      mastery_level: weightsForm.mastery,
    }
    const res = await configApi.setWeights(payload)
    if (res?.success) {
      ElMessage.success('配置已保存')
    } else {
      ElMessage.error(res?.error || '保存失败')
    }
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadWeights()
})
</script>

<style scoped>
.system-settings-container {
  padding: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.card-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: bold;
}
</style>