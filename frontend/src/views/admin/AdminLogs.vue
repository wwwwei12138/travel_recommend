<template>
  <div class="admin-page">
    <div class="page-header"><h1>操作日志</h1></div>
    <table><thead><tr><th>ID</th><th>管理员</th><th>操作</th><th>目标类型</th><th>目标ID</th><th>详情</th><th>时间</th></tr></thead>
    <tbody>
      <tr v-for="l in list" :key="l.id">
        <td>{{ l.id }}</td><td>{{ l.admin_name }}</td>
        <td><span :class="['badge', l.action]">{{ l.action }}</span></td>
        <td>{{ l.target_type }}</td><td>{{ l.target_id ?? '-' }}</td>
        <td class="detail-cell">{{ fmtDetail(l.detail) }}</td>
        <td>{{ l.created_at }}</td>
      </tr>
    </tbody></table>
    <div class="pagi"><span>共 {{ total }} 条</span></div>
  </div>
</template>
<script setup>
import { ref, onMounted } from "vue"
import { useAdminStore } from "@/stores/admin"
const adminStore = useAdminStore()
const T = () => "Bearer " + adminStore.token
const list = ref([]); const total = ref(0)
async function fetchData() {
  const r = await fetch("/api/v1/admin/logs?size=200", { headers: { Authorization: T() } })
  const d = (await r.json()).data || {}
  list.value = d.items || []; total.value = d.total || 0
}
function fmtDetail(d) { return d ? JSON.stringify(d).slice(0,60) : '-' }
onMounted(fetchData)
</script>
<style scoped>
.admin-page { background:#fff; border-radius:8px; padding:20px; box-shadow:0 2px 8px rgba(0,0,0,.06); }
.page-header { margin-bottom:16px; }
h1 { font-size:18px; margin:0; }
table { width:100%; border-collapse:collapse; font-size:13px; }
th,td { padding:10px 12px; text-align:left; border-bottom:1px solid #f0f0f0; }
th { background:#fafafa; font-weight:600; color:#555; }
.detail-cell { max-width:220px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.badge { display:inline-block; padding:2px 8px; border-radius:4px; font-size:12px; }
.badge.create { background:#f6ffed; color:#52c41a; }
.badge.update { background:#e6f7ff; color:#1890ff; }
.badge.delete { background:#fff2f0; color:#ff4d4f; }
.badge.login { background:#f9f0ff; color:#722ed1; }
.pagi { margin-top:16px; font-size:13px; color:#888; }
</style>
