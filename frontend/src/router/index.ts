import { createRouter, createWebHistory } from 'vue-router'
import type { UserRole } from '@/api/types'
import { useAuthStore } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    /** Only for logged-out visitors (login/register). */
    guestOnly?: boolean
    /** Restrict to a role; implies login is required. */
    role?: UserRole
  }
}

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'home', redirect: () => ({ name: 'login' }) },
    // One page for both: the tab follows the URL so each mode can be linked to.
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/AuthView.vue'),
      props: { mode: 'login' },
      meta: { guestOnly: true },
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('@/views/AuthView.vue'),
      props: { mode: 'register' },
      meta: { guestOnly: true },
    },

    // Homeowner
    {
      path: '/projects',
      name: 'my-projects',
      component: () => import('@/views/homeowner/MyProjectsView.vue'),
      meta: { role: 'homeowner' },
    },
    {
      path: '/projects/new',
      name: 'project-new',
      component: () => import('@/views/homeowner/ProjectCreateView.vue'),
      meta: { role: 'homeowner' },
    },
    {
      path: '/projects/:id(\\d+)',
      name: 'project-quotes',
      component: () => import('@/views/homeowner/CompareQuotesView.vue'),
      props: (r) => ({ id: Number(r.params.id) }),
      meta: { role: 'homeowner' },
    },

    // Installer
    {
      path: '/browse',
      name: 'browse',
      component: () => import('@/views/installer/BrowseProjectsView.vue'),
      meta: { role: 'installer' },
    },
    {
      path: '/browse/:id(\\d+)',
      name: 'browse-project',
      component: () => import('@/views/installer/ProjectQuoteView.vue'),
      props: (r) => ({ id: Number(r.params.id) }),
      meta: { role: 'installer' },
    },
    {
      path: '/my-quotes',
      name: 'my-quotes',
      component: () => import('@/views/installer/MyQuotesView.vue'),
      meta: { role: 'installer' },
    },
    {
      path: '/my-quotes/:id(\\d+)/edit',
      name: 'quote-edit',
      component: () => import('@/views/installer/QuoteEditView.vue'),
      props: (r) => ({ id: Number(r.params.id) }),
      meta: { role: 'installer' },
    },

    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/NotFoundView.vue'),
    },
  ],
})

export const homeFor = (role: UserRole) => ({
  name: role === 'homeowner' ? 'my-projects' : 'browse',
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  await auth.init()

  if (auth.role && (to.meta.guestOnly || to.name === 'home')) return homeFor(auth.role)
  if (to.meta.role) {
    if (!auth.role) return { name: 'login', query: { redirect: to.fullPath } }
    if (auth.role !== to.meta.role) return homeFor(auth.role)
  }
})

export default router
