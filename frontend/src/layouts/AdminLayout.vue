<template>
  <el-container class="admin-layout">
    <!-- 顶栏 -->
    <el-header class="admin-header">
      <div class="header-left">
        <el-icon class="logo-icon"><Monitor /></el-icon>
        <span class="header-title">智能错题本 · 管理控制台</span>
      </div>
      <div class="header-right">
        <el-tag type="danger" size="small" style="margin-right:12px">管理员</el-tag>
        <el-dropdown trigger="click">
          <span class="user-info">
            <el-avatar size="small" :icon="UserFilled" />
            <span style="margin-left:6px">{{ authStore.nickname || authStore.username }}</span>
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="handleLogout">
                <el-icon><SwitchButton /></el-icon>退出登录
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>

    <el-container>
      <!-- 侧边栏 -->
      <el-aside width="200px" class="admin-aside">
        <el-menu
          :default-active="activeMenu"
          router
          background-color="#1d2535"
          text-color="#c0c4cc"
          active-text-color="#409EFF"
          unique-opened
        >
          <el-menu-item v-for="item in menuItems" :key="item.index" :index="item.index">
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.title }}</span>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <!-- 主内容区 -->
      <el-main class="admin-main">
        <div class="page-breadcrumb">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/admin/dashboard' }">控制台</el-breadcrumb-item>
            <el-breadcrumb-item>{{ currentTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/store/modules/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const menuItems = [
  { index: '/admin/dashboard', title: '系统概览', icon: 'DataAnalysis' },
  { index: '/admin/users', title: '用户管理', icon: 'User' },
  { index: '/admin/tags', title: '标签管理', icon: 'CollectionTag' },
  { index: '/admin/mistakes', title: '错题管理', icon: 'DocumentChecked' },
  { index: '/admin/settings', title: '系统设置管理', icon: 'Setting' }
]

const activeMenu = computed(() => {
  const matched = menuItems.find(item => route.path.startsWith(item.index))
  return matched?.index || route.path
})
const currentTitle = computed(() => route.meta?.title || '')

const handleLogout = async () => {
  await ElMessageBox.confirm('确定退出管理员账号？', '退出确认', {
    confirmButtonText: '退出', cancelButtonText: '取消', type: 'warning'
  })
  await authStore.logout()
  ElMessage.success('已退出登录')
  router.replace('/admin/login')
}
</script>

<style scoped>
.admin-layout { height: 100vh; min-width: 0; }

.admin-header {
  background: #1d2535;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  flex-shrink: 0;
  box-shadow: 0 1px 4px rgba(0,0,0,.3);
}

.header-left { display: flex; align-items: center; gap: 10px; color: #fff; }
.logo-icon { font-size: 22px; color: #409EFF; }
.header-title { font-size: 16px; font-weight: 600; color: #fff; white-space: nowrap; }

.header-right { display: flex; align-items: center; }
.user-info { display: flex; align-items: center; cursor: pointer; color: #c0c4cc; }

.admin-aside {
  background: #1d2535;
  flex-shrink: 0;
  overflow-y: auto;
  overflow-x: hidden;
}
.admin-aside .el-menu { border-right: none; height: 100%; }

.admin-main {
  background: #f4f6fb;
  overflow: auto;
  min-width: 0;
  flex: 1;
}
.page-breadcrumb { margin-bottom: 16px; }

@media (max-width: 1200px) {
  .admin-main { padding: 16px; }
  .header-title { font-size: 14px; }
}

@media (max-width: 768px) {
  .admin-layout { flex-direction: column; }
  .admin-aside { display: none; }
  .admin-main { padding: 12px; }
}
</style>
