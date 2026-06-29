<template>
  <div class="admin-page">
    <div class="page-header"><h1>用户管理</h1><div class="search-bar"><input v-model="keyword" placeholder="搜索用户..." @input="fetchData(1)" /></div></div>
    <table><thead><tr><th>ID</th><th>用户名</th><th>昵称</th><th>角色</th><th>状态</th><th>注册时间</th><th>操作</th></tr></thead>
    <tbody>
      <tr v-for="u in list" :key="u.id">
        <td>{{ u.id }}</td><td>{{ u.username }}</td><td>{{ u.nickname || '-' }}</td>
        <td><span :class="['badge', u.role==='admin'?'admin':'user']">{{ u.role }}</span></td>
        <td><span :class="['badge', u.status===1?'active':'disabled']">{{ u.status===1?'正常':'已禁用' }}</span></td>
        <td>{{ u.created_at }}</td>
        <td class="actions">
          <button class="btn-sm" @click="toggleStatus(u)">{{ u.status===1?'禁用':'启用' }}</button>
          <button class="btn-sm danger" @click="softDel(u)">删除</button>
        </td>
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
const list = ref([]); const total = ref(0); const keyword = ref("")

async function api(url, opt) {
  const r = await fetch(url, { headers: { Authorization: T(), "Content-Type": "application/json" }, ...opt })
  const d = await r.json(); return d.data || {}
}
async function fetchData() {
  const q = keyword.value ? "&keyword="+keyword.value : ""
  const d = await api("/api/v1/admin/users?size=100"+q)
  list.value = d.items || []; total.value = d.total || 0
}
async function toggleStatus(u) {
  await api("/api/v1/admin/users/"+u.id+"/status", { method:"POST", body:JSON.stringify({status: u.status===1?0:1}) })
  u.status = u.status===1?0:1
}
async function softDel(u) { if(!confirm("确认删除用户 "+u.username+"？")) return; await api("/api/v1/admin/users/"+u.id, { method:"DELETE" }); fetchData() }
onMounted(fetchData)
</script>
<style scoped>
.admin-page { background:#fff; border-radius:8px; padding:20px; box-shadow:0 2px 8px rgba(0,0,0,.06); }
.page-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; }
h1 { font-size:18px; margin:0; }
.search-bar input { padding:8px 12px; border:1px solid #ddd; border-radius:6px; font-size:13px; width:200px; }
table { width:100%; border-collapse:collapse; font-size:13px; }
th,td { padding:10px 12px; text-align:left; border-bottom:1px solid #f0f0f0; }
th { background:#fafafa; font-weight:600; color:#555; }
.badge { display:inline-block; padding:2px 8px; border-radius:4px; font-size:12px; }
.badge.admin { background:#e6f7ff; color:#1890ff; }
.badge.user { background:#f6ffed; color:#52c41a; }
.badge.active { background:#f6ffed; color:#52c41a; }
.badge.disabled { background:#fff2f0; color:#ff4d4f; }
.btn-sm { padding:4px 12px; border:1px solid #ddd; border-radius:4px; background:#fff; cursor:pointer; font-size:12px; margin-right:4px; }
.btn-sm:hover { border-color:#1890ff; color:#1890ff; }
.btn-sm.danger:hover { border-color:#ff4d4f; color:#ff4d4f; }
.pagi { margin-top:16px; font-size:13px; color:#888; }
</style>