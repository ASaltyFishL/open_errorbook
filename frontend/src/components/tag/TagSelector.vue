<template>
  <div class="tag-selector">
    <el-select
      v-model="selectedTags"
      multiple
      filterable
      allow-create
      default-first-option
      placeholder="选择或输入标签"
      style="width: 100%"
      @change="handleChange"
    >
      <el-option
        v-for="tag in availableTags"
        :key="tag.id"
        :label="tag.name"
        :value="tag.name"
      />
    </el-select>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { tagApi } from '@/api'

const props = defineProps({
  modelValue: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:modelValue'])

const selectedTags = ref([...props.modelValue])
const availableTags = ref([])

onMounted(async () => {
  try {
    const response = await tagApi.getTags({ user_only: true })
    if (response.success) {
      availableTags.value = response.tags || []
    }
  } catch (error) {
    console.error('获取标签列表失败:', error)
  }
})

watch(() => props.modelValue, (newVal) => {
  selectedTags.value = [...newVal]
}, { deep: true })

const handleChange = (value) => {
  emit('update:modelValue', value)
}
</script>

<style scoped>
.tag-selector {
  width: 100%;
}
</style>
