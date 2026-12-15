<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const links = computed(() => {
  if (auth.role === 'homeowner') return [{ to: '/projects', label: 'My projects' }]
  if (auth.role === 'installer')
    return [
      { to: '/browse', label: 'Open projects' },
      { to: '/my-quotes', label: 'My quotes' },
    ]
  return []
})

function logout() {
  auth.logout()
  router.push({ name: 'login' })
}
</script>

<template>
  <header class="topbar">
    <div class="topbar-inner">
      <RouterLink to="/" class="brand"
        ><span class="sun" aria-hidden="true"></span>SolarMatch</RouterLink
      >
      <nav v-if="auth.user">
        <RouterLink v-for="l in links" :key="l.to" :to="l.to">{{ l.label }}</RouterLink>
      </nav>
      <div class="account">
        <template v-if="auth.user">
          <span class="who">
            {{ auth.user.company_name ?? auth.user.full_name }}
            <span class="role">{{ auth.user.role }}</span>
          </span>
          <button class="btn btn-sm" @click="logout">Log out</button>
        </template>
        <template v-else>
          <RouterLink to="/login" class="btn btn-sm">Log in</RouterLink>
          <RouterLink to="/register" class="btn btn-sm btn-primary">Sign up</RouterLink>
        </template>
      </div>
    </div>
  </header>
  <RouterView />
</template>

<style scoped>
.topbar {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
}
.topbar-inner {
  max-width: 1080px;
  margin: 0 auto;
  padding: 0.7rem 16px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1.5rem;
}
.brand {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 700;
  font-size: 1.1rem;
  color: var(--text);
  text-decoration: none;
}
.sun {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 4px var(--accent-soft);
}
nav {
  display: flex;
  gap: 0.25rem;
  flex: 1;
}
nav a {
  padding: 0.35rem 0.7rem;
  border-radius: 6px;
  color: var(--text-muted);
  text-decoration: none;
  font-weight: 550;
}
nav a:hover {
  color: var(--text);
}
nav a.router-link-active {
  color: var(--text);
  background: var(--surface-muted);
}
.account {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-left: auto;
}
.who {
  font-size: 0.9rem;
  font-weight: 550;
}
.role {
  margin-left: 0.35rem;
  font-size: 0.75rem;
  font-weight: 500;
  color: var(--text-muted);
  text-transform: capitalize;
}
@media (max-width: 560px) {
  .who {
    display: none;
  }
  nav {
    order: 3;
    flex-basis: 100%;
  }
}
</style>
