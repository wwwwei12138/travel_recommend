<template>
  <div class="admin-dashboard">
    <h1>系统概览</h1>
    <div class="stats-grid">
      <div class="stat-card" v-for="s in stats" :key="s.label">
        <div class="stat-value">{{ s.value }}</div>
        <div class="stat-label">{{ s.label }}</div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, onMounted } from "vue"
import { useAdminStore } from "@/stores/admin"
const adminStore = useAdminStore()
const stats = ref([])
const token = () => adminStore.token

async function api(url) {
  const r = await fetch(url, { headers: { Authorization: "Bearer " + token() } })
  return (await r.json()).data || {}
}
onMounted(async () => {
  try {
    const [sp, cm, u] = await Promise.all([api("/api/v1/admin/spots?size=1"), api("/api/v1/admin/comments?size=1"), api("/api/v1/admin/users?size=1")])
    stats.value = [
      { label: "景点总数", value: sp.total || 0 },
      { label: "评论总数", value: cm.total || 0 },
      { label: "用户总数", value: u.total || 0 },
    ]
  } catch(e) { stats.value = [{label:"加载失败",value:"-"}] }
})
</script>
<style scoped>
h1 { font-size: 20px; color: #333; margin: 0 0 20px; }
.stats-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px,1fr)); gap: 16px; }
.stat-card {
  background: #fff; border-radius: 8px; padding: 24px; text-align: center;
  box-shadow: 0 2px 8px rgba(0,0,0,.06);
}
.stat-value { font-size: 32px; font-weight: bold; color: #1890ff; }
.stat-label { font-size: 14px; color: #888; margin-top: 8px; }
</style>
