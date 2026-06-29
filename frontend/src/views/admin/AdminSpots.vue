<template>
  <div class="admin-page">
    <div class="page-header"><h1>景点管理</h1><div class="search-bar"><input v-model="keyword" placeholder="搜索景点..." @input="fetchData(1)" /></div></div>
    <table><thead><tr><th>ID</th><th>名称</th><th>城市</th><th>标签</th><th>热度</th><th>状态</th><th>操作</th></tr></thead>
    <tbody>
      <tr v-for="s in list" :key="s.id">
        <td>{{ s.id }}</td><td>{{ s.name }}</td><td>{{ s.city }}</td>
        <td><span class="tag" v-for="t in s.tags" :key="t">{{ t }}</span></td>
        <td>{{ s.heat_score }}</td>
        <td><span :class="['badge', s.status===1?'active':'disabled']">{{ s.status===1?'上架':'已下架' }}</span></td>
        <td class="actions"><button class="btn-sm danger" @click="softDel(s)">删除</button></td>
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
  const r = await fetch(url, { headers: { Authorization: T(), "Content-Type":"application/json" }, ...opt })
  return (await r.json()).data || {}
}
async function fetchData() {
  const q = keyword.value ? "&keyword="+keyword.value : ""
  const d = await api("/api/v1/admin/spots?size=200"+q)
  list.value = d.items || []; total.value = d.total || 0
}
async function softDel(s) { if(!confirm("确认下架景点 "+s.name+"？")) return; await api("/api/v1/admin/spots/"+s.id, { method:"DELETE" }); fetchData() }
onMounted(fetchData)
</script>
<style scoped>
/* same styles as users page */
.admin-page { background:#fff; border-radius:8px; padding:20px; box-shadow:0 2px 8px rgba(0,0,0,.06); }
.page-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; }
h1 { font-size:18px; margin:0; }
.search-bar input { padding:8px 12px; border:1px solid #ddd; border-radius:6px; font-size:13px; width:200px; }
table { width:100%; border-collapse:collapse; font-size:13px; }
th,td { padding:10px 12px; text-align:left; border-bottom:1px solid #f0f0f0; }
th { background:#fafafa; font-weight:600; color:#555; }
.tag { display:inline-block; padding:1px 6px; border-radius:3px; background:#f0f5ff; color:#2f54eb; font-size:11px; margin-right:4px; }
.badge { display:inline-block; padding:2px 8px; border-radius:4px; font-size:12px; }
.badge.active { background:#f6ffed; color:#52c41a; }
.badge.disabled { background:#fff2f0; color:#ff4d4f; }
.btn-sm { padding:4px 12px; border:1px solid #ddd; border-radius:4px; background:#fff; cursor:pointer; font-size:12px; }
.btn-sm.danger:hover { border-color:#ff4d4f; color:#ff4d4f; }
.pagi { margin-top:16px; font-size:13px; color:#888; }
</style>
