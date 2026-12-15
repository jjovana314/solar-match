<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <main class="container">
    <div class="card empty">
      <h1>Page not found</h1>
      <p>The page you are looking for does not exist.</p>
      <RouterLink to="/" class="btn">Go home</RouterLink>
    </div>
  </main>
</template>
