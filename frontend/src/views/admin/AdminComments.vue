<template>
  <div class="admin-page">
    <div class="page-header"><h1>评论审核</h1>
      <div class="tabs">
        <button :class="['tab', f===null?'active':'']" @click="f=null;fetchData()">全部</button>
        <button :class="['tab', f===1?'active':'']" @click="f=1;fetchData()">已通过</button>
        <button :class="['tab', f===0?'active':'']" @click="f=0;fetchData()">待审核</button>
      </div>
    </div>
    <table><thead><tr><th>ID</th><th>景点</th><th>用户</th><th>评分</th><th>内容</th><th>状态</th><th>时间</th><th>操作</th></tr></thead>
    <tbody>
      <tr v-for="c in list" :key="c.id">
        <td>{{ c.id }}</td><td>{{ c.spot_name }}</td><td>{{ c.user }}</td><td>{{ c.rating }}</td>
        <td class="content-cell">{{ c.content.slice(0,40) }}{{ c.content.length>40?'...':'' }}</td>
        <td><span :class="['badge', c.status===1?'active':c.status===0?'pending':'disabled']">{{ c.status===1?'通过':c.status===0?'待审核':'驳回' }}</span></td>
        <td>{{ c.created_at }}</td>
        <td class="actions">
          <button v-if="c.status!==1" class="btn-sm" @click="audit(c,1)">通过</button>
          <button v-if="c.status===1" class="btn-sm danger" @click="audit(c,0)">驳回</button>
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
const list = ref([]); const total = ref(0); const f = ref(null)
async function api(url, opt) {
  const r = await fetch(url, { headers: { Authorization: T(), "Content-Type":"application/json" }, ...opt })
  return (await r.json()).data || {}
}
async function fetchData() {
  const s = f.value !== null ? "&status=" + f.value : ""
  const d = await api("/api/v1/admin/comments?size=200"+s)
  list.value = d.items || []; total.value = d.total || 0
}
async function audit(c, status) {
  await api("/api/v1/admin/comments/"+c.id+"/audit", { method:"POST", body:JSON.stringify({status}) })
  c.status = status
}
onMounted(fetchData)
</script>
<style scoped>
.admin-page { background:#fff; border-radius:8px; padding:20px; box-shadow:0 2px 8px rgba(0,0,0,.06); }
.page-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; }
h1 { font-size:18px; margin:0; }
.tabs { display:flex; gap:6px; }
.tab { padding:6px 14px; border:1px solid #ddd; border-radius:6px; background:#fff; cursor:pointer; font-size:12px; }
.tab.active { background:#1890ff; color:#fff; border-color:#1890ff; }
table { width:100%; border-collapse:collapse; font-size:13px; }
th,td { padding:10px 12px; text-align:left; border-bottom:1px solid #f0f0f0; }
th { background:#fafafa; font-weight:600; color:#555; }
.content-cell { max-width:300px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.badge { display:inline-block; padding:2px 8px; border-radius:4px; font-size:12px; }
.badge.active { background:#f6ffed; color:#52c41a; }
.badge.pending { background:#fffbe6; color:#faad14; }
.badge.disabled { background:#fff2f0; color:#ff4d4f; }
.btn-sm { padding:4px 12px; border:1px solid #ddd; border-radius:4px; background:#fff; cursor:pointer; font-size:12px; margin-right:4px; }
.btn-sm:hover { border-color:#1890ff; color:#1890ff; }
.btn-sm.danger:hover { border-color:#ff4d4f; color:#ff4d4f; }
.pagi { margin-top:16px; font-size:13px; color:#888; }
</style>
