import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/store/modules/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false, title: '登录' }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { requiresAuth: false, title: '注册' }
  },
  {
    path: '/admin/login',
    name: 'AdminLogin',
    component: () => import('@/views/admin/AdminLogin.vue'),
    meta: { requiresAuth: false, title: '管理员登录' }
  },
  {
    path: '/admin',
    component: () => import('@/layouts/AdminLayout.vue'),
    redirect: '/admin/dashboard',
    meta: { requiresAuth: true, requiresAdmin: true },
    children: [
      {
        path: 'dashboard',
        name: 'AdminDashboard',
        component: () => import('@/views/admin/AdminDashboard.vue'),
        meta: { title: '系统概览', requiresAuth: true, requiresAdmin: true }
      },
      {
        path: 'users',
        name: 'AdminUsers',
        component: () => import('@/views/admin/AdminUsers.vue'),
        meta: { title: '用户管理', requiresAuth: true, requiresAdmin: true }
      },
      {
        path: 'users/:id',
        name: 'AdminUserDetail',
        component: () => import('@/views/admin/AdminUserDetail.vue'),
        meta: { title: '用户详情', requiresAuth: true, requiresAdmin: true }
        },
        {
          path: 'mistakes',
          name: 'AdminMistakes',
          component: () => import('@/views/admin/AdminMistakes.vue'),
          meta: { title: '错题管理', requiresAuth: true, requiresAdmin: true }
        },
        {
          path: 'tags',
          name: 'AdminTags',
          component: () => import('@/views/admin/AdminTags.vue'),
          meta: { title: '标签管理', requiresAuth: true, requiresAdmin: true }
        },
        {
          path: 'settings',
          name: 'AdminSettings',
          component: () => import('@/views/admin/AdminSettings.vue'),
          meta: { title: '系统设置管理', requiresAuth: true, requiresAdmin: true }
      }
    ]
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    redirect: '/dashboard',
    meta: { requiresAuth: true },
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '仪表盘' }
      },
      {
        path: 'analysis',
        name: 'Analysis',
        component: () => import('@/views/Analysis.vue'),
        meta: { title: '数据分析' }
      },
      {
        path: 'mistakes',
        name: 'Mistakes',
        component: () => import('@/views/Mistakes.vue'),
        meta: { title: '错题管理' }
      },
      {
        path: 'tags',
        name: 'Tags',
        component: () => import('@/views/Tags.vue'),
        meta: { title: '标签管理' }
      },
      {
        path: 'practice',
        name: 'Practice',
        component: () => import('@/views/Practice.vue'),
        meta: { title: '练习' }
      },
      {
        path: 'practice-history',
        name: 'PracticeHistory',
        component: () => import('@/views/PracticeHistory.vue'),
        meta: { title: '练习历史' }
      },
      {
        path: 'knowledge-graph',
        name: 'KnowledgeGraph',
        component: () => import('@/views/KnowledgeGraph.vue'),
        meta: { title: '知识图谱' }
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/Settings.vue'),
        redirect: '/settings/profile',
        meta: { title: '系统设置' },
        children: [
          {
            path: 'profile',
            name: 'ProfileSettings',
            component: () => import('@/views/settings/ProfileSettings.vue'),
            meta: { title: '个人设置' }
          },
          {
            path: 'system',
            name: 'SystemSettings',
            component: () => import('@/views/settings/SystemSettings.vue'),
            meta: { title: '系统配置' }
          },
          {
            path: 'api',
            name: 'ApiSettings',
            component: () => import('@/views/settings/ApiSettings.vue'),
            meta: { title: 'API 配置' }
          }
        ]
      }
    ]
  },
  // 404 兜底路由
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    redirect: '/dashboard'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore()
  const token = localStorage.getItem('auth_token')
  const role = localStorage.getItem('auth_role') || 'user'

  // ── 不需要认证的页面 ──
  if (!to.meta.requiresAuth && !to.matched.some(r => r.meta.requiresAuth)) {
    // 已登录时访问登录页 → 跳转对应首页
    if (token && to.path === '/login') {
      return next(role === 'admin' ? '/admin/dashboard' : '/')
    }
    if (token && to.path === '/admin/login') {
      return next(role === 'admin' ? '/admin/dashboard' : '/')
    }
    return next()
  }

  // ── 需要认证但无 token ──
  if (!token) {
    // 区分是管理端还是用户端
    const isAdminRoute = to.path.startsWith('/admin')
    return next(isAdminRoute ? '/admin/login' : '/login')
  }

  // ── 有 token，确保 store 已初始化 ──
  if (!authStore.isAuthenticated) {
    try {
      await authStore.checkAuth()
    } catch {
      const isAdminRoute = to.path.startsWith('/admin')
      return next(isAdminRoute ? '/admin/login' : '/login')
    }
  }

  const currentRole = authStore.role || role

  // ── 角色隔离检查 ──
  const isAdminRoute = to.path.startsWith('/admin') || to.matched.some(r => r.meta.requiresAdmin)
  
  if (isAdminRoute && currentRole !== 'admin') {
    // 普通用户试图访问管理端 → 提示无权限，跳转管理登录页
    return next({ path: '/admin/login', query: { error: 'needAdmin' } })
  }

  if (!isAdminRoute && currentRole === 'admin') {
    // 管理员试图访问用户端 → 踢回管理端
    return next('/admin/dashboard')
  }

  next()
})

// 设置页面标题
router.afterEach((to) => {
  const title = to.meta?.title
  document.title = title ? `${title} - 错题本` : '错题本'
})

export default router
