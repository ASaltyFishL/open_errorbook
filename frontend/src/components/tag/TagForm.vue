<template>
  <el-dialog
    v-model="dialogVisible"
    :title="tag ? '编辑标签' : '新增标签'"
    width="500px"
    @close="handleClose"
  >
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="80px"
    >
      <el-form-item label="标签名称" prop="name">
        <el-input
          v-model="form.name"
          placeholder="请输入标签名称"
        />
      </el-form-item>

      <el-form-item label="标签类型" prop="type">
        <el-select
          v-model="form.type"
          placeholder="选择标签类型"
          style="width: 100%"
          @change="handleTypeChange"
        >
          <el-option label="知识点" value="knowledge_point" />
          <el-option label="题型" value="question_type" />
          <el-option label="错因" value="error_reason" />
          <el-option label="自定义" value="custom" />
        </el-select>
      </el-form-item>

      <el-form-item label="父标签">
        <el-select
          v-model="form.parent_id"
          placeholder="无（作为顶级标签）"
          clearable
          style="width: 100%"
          :loading="parentLoading"
        >
          <el-option
            v-for="p in parentOptions"
            :key="p.id"
            :label="p.name"
            :value="p.id"
            :disabled="tag && p.id === tag.id"
          />
        </el-select>
        <div class="form-tip">选择后将作为子标签归入该分类下</div>
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button type="primary" :loading="loading" @click="handleSubmit">
        确定
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, computed, onMounted } from 'vue'
import { useTagStore } from '@/store/modules/tag'
import { tagApi } from '@/api'
import { ElMessage } from 'element-plus'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  tag: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['update:modelValue', 'success'])

const tagStore = useTagStore()
const formRef = ref(null)
const loading = ref(false)
const parentLoading = ref(false)
const parentOptions = ref([])

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

const form = reactive({
  name: '',
  type: 'custom',
  parent_id: null
})

const rules = {
  name: [
    { required: true, message: '请输入标签名称', trigger: 'blur' }
  ],
  type: [
    { required: true, message: '请选择标签类型', trigger: 'change' }
  ]
}

// 加载可选的父标签
const loadParentOptions = async (type) => {
  parentLoading.value = true
  try {
    const params = type ? { type } : {}
    const res = await tagApi.getParentTags(params)
    if (res?.success) {
      parentOptions.value = res.tags || []
    }
  } catch (e) {
    console.error('加载父标签失败:', e)
  } finally {
    parentLoading.value = false
  }
}

// 类型变化时重新加载父标签选项
const handleTypeChange = (type) => {
  form.parent_id = null
  loadParentOptions(type)
}

watch(() => props.tag, (newVal) => {
  if (newVal) {
    form.name = newVal.name || ''
    form.type = newVal.type || 'custom'
    form.parent_id = newVal.parent_id || null
  } else {
    form.name = ''
    form.type = 'custom'
    form.parent_id = null
  }
}, { immediate: true })

watch(() => props.modelValue, (visible) => {
  if (visible) {
    loadParentOptions(form.type !== 'custom' ? form.type : null)
  }
})

const handleSubmit = async () => {
  if (!formRef.value) return

  await formRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const payload = {
          name: form.name,
          type: form.type,
          parent_id: form.parent_id || null
        }
        let result
        if (props.tag) {
          result = await tagStore.updateTag(props.tag.id, payload)
        } else {
          result = await tagStore.createTag(payload)
        }

        if (result.success) {
          ElMessage.success(props.tag ? '更新成功' : '创建成功')
          emit('success')
        } else {
          ElMessage.error(result.error || '操作失败')
        }
      } catch (error) {
        ElMessage.error('操作失败，请稍后重试')
      } finally {
        loading.value = false
      }
    }
  })
}

const handleClose = () => {
  dialogVisible.value = false
  if (formRef.value) {
    formRef.value.resetFields()
  }
}
</script>

<style scoped>
.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}
</style>
