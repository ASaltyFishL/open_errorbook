import { defineStore } from 'pinia'
import { mistakeApi } from '@/api'

export const useMistakeStore = defineStore('mistake', {
  state: () => ({
    mistakes: [],
    currentMistake: null,
    loading: false,
    pagination: {
      page: 1,
      pageSize: 20,
      total: 0
    },
    filters: {
      category: '',
      isArchived: false,
      keyword: ''
    }
  }),

  actions: {
    /**
     * 获取错题列表
     */
    async fetchMistakes(params = {}) {
      this.loading = true
      try {
        const queryParams = {
          page: this.pagination.page,
          page_size: this.pagination.pageSize,
          is_archived: this.filters.isArchived || undefined,
          ...params
        }

        // 移除值为 undefined/null/空字符串的参数
        Object.keys(queryParams).forEach(key => {
          if (queryParams[key] === undefined || queryParams[key] === null || queryParams[key] === '') {
            delete queryParams[key]
          }
        })

        const response = await mistakeApi.getMistakes(queryParams)
        
        if (response.success) {
          this.mistakes = response.mistakes || []
          // 如果后端返回了分页信息，更新pagination
          if (response.total !== undefined) {
            this.pagination.total = response.total
          }
        }
      } catch (error) {
        console.error('获取错题列表失败:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    /**
     * 获取错题详情
     */
    async fetchMistakeDetail(id) {
      try {
        const response = await mistakeApi.getMistake(id)
        if (response.success) {
          this.currentMistake = response.mistake
        }
        return response
      } catch (error) {
        console.error('获取错题详情失败:', error)
        throw error
      }
    },

    /**
     * 创建错题
     */
    async createMistake(data) {
      try {
        const response = await mistakeApi.createMistake(data)
        if (response.success) {
          // 创建成功后刷新列表
          await this.fetchMistakes()
          return { success: true, mistake: response.mistake }
        }
        return { success: false, error: response.error }
      } catch (error) {
        return { success: false, error: error.message }
      }
    },

    /**
     * 更新错题
     */
    async updateMistake(id, data) {
      try {
        const response = await mistakeApi.updateMistake(id, data)
        if (response.success) {
          // 更新成功后刷新列表
          await this.fetchMistakes()
          return { success: true, mistake: response.mistake }
        }
        return { success: false, error: response.error }
      } catch (error) {
        return { success: false, error: error.message }
      }
    },

    /**
     * 删除错题
     */
    async deleteMistake(id) {
      try {
        const response = await mistakeApi.deleteMistake(id)
        if (response.success) {
          // 删除成功后刷新列表
          await this.fetchMistakes()
          return { success: true }
        }
        return { success: false, error: response.error }
      } catch (error) {
        return { success: false, error: error.message }
      }
    },

    /**
     * 搜索错题
     */
    async searchMistakes(keyword) {
      this.loading = true
      try {
        const response = await mistakeApi.searchMistakes(keyword, {
          page: this.pagination.page,
          page_size: this.pagination.pageSize
        })
        
        if (response.success) {
          this.mistakes = response.mistakes || []
        }
      } catch (error) {
        console.error('搜索错题失败:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    /**
     * 设置筛选条件
     */
    setFilters(filters) {
      this.filters = { ...this.filters, ...filters }
      this.pagination.page = 1 // 重置页码
    },

    /**
     * 设置分页
     */
    setPagination(pagination) {
      this.pagination = { ...this.pagination, ...pagination }
    }
  }
})
