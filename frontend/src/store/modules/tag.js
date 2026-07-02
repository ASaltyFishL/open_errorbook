import { defineStore } from 'pinia'
import { tagApi } from '@/api'

export const useTagStore = defineStore('tag', {
  state: () => ({
    tags: [],
    loading: false,
    filterType: '' // 筛选类型：knowledge_point/question_type/error_reason/custom
  }),

  actions: {
    /**
     * 获取标签列表
     */
    async fetchTags(params = {}) {
      this.loading = true
      try {
        const queryParams = {
          type: this.filterType || undefined,
          user_only: true,
          ...params
        }

        const response = await tagApi.getTags(queryParams)
        
        if (response.success) {
          this.tags = response.tags || []
        }
      } catch (error) {
        console.error('获取标签列表失败:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    /**
     * 创建标签
     */
    async createTag(data) {
      try {
        const response = await tagApi.createTag(data)
        if (response.success) {
          // 创建成功后刷新列表
          await this.fetchTags()
          return { success: true, tag: response.tag }
        }
        return { success: false, error: response.error }
      } catch (error) {
        return { success: false, error: error.message }
      }
    },

    /**
     * 更新标签
     */
    async updateTag(id, data) {
      try {
        const response = await tagApi.updateTag(id, data)
        if (response.success) {
          // 更新成功后刷新列表
          await this.fetchTags()
          return { success: true, tag: response.tag }
        }
        return { success: false, error: response.error }
      } catch (error) {
        return { success: false, error: error.message }
      }
    },

    /**
     * 删除标签
     */
    async deleteTag(id) {
      try {
        const response = await tagApi.deleteTag(id)
        if (response.success) {
          // 删除成功后刷新列表
          await this.fetchTags()
          return { success: true }
        }
        return { success: false, error: response.error }
      } catch (error) {
        return { success: false, error: error.message }
      }
    },

    /**
     * 设置筛选类型
     */
    setFilterType(type) {
      this.filterType = type
    }
  }
})
