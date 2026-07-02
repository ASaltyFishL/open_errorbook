<template>
  <el-container class="main-layout">
    <el-header class="header">
      <div class="header-left">
        <el-avatar size="medium" :icon="Reading" class="header-logo" />
        <h2 class="header-title">智能错题本系统</h2>
      </div>
      <div class="header-right">
        <el-dropdown trigger="click" class="user-dropdown">
          <span class="user-info">
            <el-avatar size="small" :icon="User" />
            <span class="user-name">{{ authStore.nickname || authStore.username }}</span>
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="navigateToProfile">
                <el-icon><UserFilled /></el-icon>
                <span>个人资料</span>
              </el-dropdown-item>
              <el-dropdown-item @click="handleLogout">
                <el-icon><SwitchButton /></el-icon>
                <span>退出登录</span>
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>
    
    <el-container>
      <el-aside width="200px" class="sidebar">
        <el-menu
          :default-active="activeMenu"
          router
          class="sidebar-menu"
          active-text-color="#409EFF"
          background-color="#fff"
          text-color="#303133"
          unique-opened
        >
          <el-sub-menu index="/">
            <template #title>
              <el-icon><HomeFilled /></el-icon>
              <span>首页</span>
            </template>
            <el-menu-item index="/dashboard">
              <el-icon><DataLine /></el-icon>
              <span>仪表盘</span>
            </el-menu-item>
            <el-menu-item index="/analysis">
              <el-icon><PieChart /></el-icon>
              <span>数据分析</span>
            </el-menu-item>
          </el-sub-menu>
          <el-menu-item index="/mistakes">
            <el-icon><DocumentChecked /></el-icon>
            <span>错题管理</span>
          </el-menu-item>
          <el-menu-item index="/tags">
            <el-icon><CollectionTag /></el-icon>
            <span>标签管理</span>
          </el-menu-item>
          <el-menu-item index="/knowledge-graph">
            <el-icon><Share /></el-icon>
            <span>知识图谱</span>
          </el-menu-item>
          <el-menu-item index="/practice">
            <el-icon><EditPen /></el-icon>
            <span>练习</span>
          </el-menu-item>
          <el-sub-menu index="/settings">
            <template #title>
              <el-icon><Tools /></el-icon>
              <span>系统设置</span>
            </template>
            <el-menu-item index="/settings/profile">
              <el-icon><UserFilled /></el-icon>
              <span>个人设置</span>
            </el-menu-item>
            <el-menu-item index="/settings/system">
              <el-icon><Setting /></el-icon>
              <span>系统配置</span>
            </el-menu-item>
            <el-menu-item index="/settings/api">
              <el-icon><Key /></el-icon>
              <span>API 配置</span>
            </el-menu-item>
          </el-sub-menu>
        </el-menu>
      </el-aside>
      
      <el-main class="main-content">
        <el-breadcrumb separator="/" class="breadcrumb">
          <el-breadcrumb-item v-for="item in breadcrumbItems" :key="item.path" :to="item.path">
            {{ item.title }}
          </el-breadcrumb-item>
        </el-breadcrumb>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/store/modules/auth'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Reading, User, ArrowDown, HomeFilled, DataLine, PieChart,
  DocumentChecked, CollectionTag, Setting, Tools, Share, EditPen, Key, UserFilled, SwitchButton
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const activeMenu = computed(() => route.path)

const breadcrumbItems = computed(() => {
  const items = []
  const path = route.path
  
  if (path.startsWith('/dashboard')) {
    items.push({ path: '/dashboard', title: '仪表盘' })
  } else if (path.startsWith('/analysis')) {
    items.push({ path: '/analysis', title: '数据分析' })
  } else if (path.startsWith('/mistakes')) {
    items.push({ path: '/mistakes', title: '错题管理' })
  } else if (path.startsWith('/tags')) {
    items.push({ path: '/tags', title: '标签管理' })
  } else if (path.startsWith('/knowledge-graph')) {
    items.push({ path: '/knowledge-graph', title: '知识图谱' })
  } else if (path.startsWith('/practice')) {
    items.push({ path: '/practice', title: '练习' })
  } else if (path.startsWith('/settings/profile')) {
    items.push({ path: '/settings', title: '系统设置' })
    items.push({ path: '/settings/profile', title: '个人设置' })
  } else if (path.startsWith('/settings/system')) {
    items.push({ path: '/settings', title: '系统设置' })
    items.push({ path: '/settings/system', title: '系统配置' })
  } else if (path.startsWith('/settings/api')) {
    items.push({ path: '/settings', title: '系统设置' })
    items.push({ path: '/settings/api', title: 'API 配置' })
  }
  
  return items
})

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await authStore.logout()
    ElMessage.success('已退出登录')
    router.replace('/login')
  } catch {
    // 用户取消
  }
}

const navigateToProfile = () => {
  router.push('/settings/profile')
}
</script>

<style scoped>
.main-layout {
  height: 100vh;
  min-width: 0;
  background-color: #f5f7fa;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background-color: #fff;
  color: #303133;
  padding: 0 24px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  height: 60px;
  flex-shrink: 0;
  z-index: 10;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-logo {
  background-color: #409eff;
}

.header-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.user-dropdown {
  cursor: pointer;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 12px;
  border-radius: 20px;
  transition: all 0.3s ease;
}

.user-info:hover {
  background-color: rgba(64, 158, 255, 0.1);
}

.user-name {
  font-size: 14px;
  color: #303133;
}

.sidebar {
  background-color: #fff;
  border-right: 1px solid #e4e7ed;
  box-shadow: 2px 0 6px rgba(0, 21, 41, 0.05);
  flex-shrink: 0;
  overflow-y: auto;
  overflow-x: hidden;
}

.sidebar-menu {
  border-right: none;
  height: 100%;
}

.sidebar-menu .el-menu-item {
  height: 48px;
  line-height: 48px;
  margin: 0 12px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 20px !important;
}

.sidebar-menu .el-sub-menu__title {
  height: 48px;
  line-height: 48px;
  margin: 0 12px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 20px !important;
}

.sidebar-menu .el-menu-item .el-icon,
.sidebar-menu .el-sub-menu__title .el-icon {
  width: 18px;
  min-width: 18px;
  margin-right: 8px;
}

.sidebar-menu .el-sub-menu__title:hover,
.sidebar-menu .el-menu-item:hover {
  background-color: rgba(64, 158, 255, 0.1) !important;
}

.sidebar-menu .el-menu-item.is-active {
  background-color: rgba(64, 158, 255, 0.2) !important;
}

.main-content {
  padding: 24px;
  background-color: #f5f7fa;
  overflow: auto;
  min-width: 0;
  flex: 1;
}

.breadcrumb {
  margin-bottom: 24px;
  background-color: #fff;
  padding: 12px 16px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .header-title {
    font-size: 16px;
  }

  .main-content {
    padding: 16px;
  }
}

@media (max-width: 768px) {
  .main-layout {
    flex-direction: column;
  }
  
  .header {
    padding: 0 16px;
  }
  
  .header-title {
    font-size: 15px;
  }
  
  .el-aside {
    width: 100% !important;
    height: auto;
    border-right: none;
    border-bottom: 1px solid #e4e7ed;
  }
  
  .sidebar-menu {
    display: flex;
    overflow-x: auto;
    height: auto;
    padding: 8px 0;
  }
  
  .sidebar-menu .el-menu-item,
  .sidebar-menu .el-sub-menu__title {
    white-space: nowrap;
    margin: 0 8px;
  }
  
  .main-content {
    padding: 12px;
  }
}
</style>