<template>
  <div class="admin-layout" v-if="adminStore.isLoggedIn">
    <aside class="sidebar">
      <div class="logo">&#x2699; 管理后台</div>
      <nav>
        <router-link v-for="item in menus" :key="item.path" :to="item.path" class="nav-item" active-class="active">
          <span class="nav-icon"><Icon :name="item.icon" :size="16" /></span>
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>
      <div class="sidebar-footer">
        <div class="admin-info">{{ adminStore.userInfo?.nickname || '' }}</div>
        <a @click="logout" class="logout-btn">退出登录</a>
      </div>
    </aside>
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { useRouter } from "vue-router"
import { useAdminStore } from "@/stores/admin"
import Icon from "@/components/Icon.vue"

const router = useRouter()
const adminStore = useAdminStore()

if (!adminStore.isLoggedIn) { router.push("/admin/login") }

const menus = [
  { path: "/admin/dashboard", icon: "chart", label: "概览" },
  { path: "/admin/users", icon: "group", label: "用户管理" },
  { path: "/admin/spots", icon: "map", label: "景点管理" },
  { path: "/admin/comments", icon: "message", label: "评论审核" },
  { path: "/admin/logs", icon: "file_list", label: "操作日志" },
]

const logout = () => { adminStore.logout(); router.push("/admin/login") }
</script>

<style scoped>
.admin-layout { display: flex; min-height: 100vh; background: #f0f2f5; }
.sidebar {
  width: 220px; background: #001529; color: #fff; display: flex;
  flex-direction: column; position: fixed; height: 100vh;
}
.logo { padding: 20px; font-size: 18px; font-weight: bold; text-align: center; border-bottom: 1px solid rgba(255,255,255,.1); }
nav { flex: 1; padding: 12px 0; }
.nav-item {
  display: flex; align-items: center; gap: 10px; padding: 12px 24px;
  color: rgba(255,255,255,.65); text-decoration: none; font-size: 14px; transition: all .2s;
}
.nav-item:hover { color: #fff; background: rgba(255,255,255,.08); }
.nav-item.active { color: #fff; background: #1890ff; }
.nav-icon { font-size: 16px; }
.sidebar-footer { padding: 16px 20px; border-top: 1px solid rgba(255,255,255,.1); }
.admin-info { font-size: 13px; color: rgba(255,255,255,.65); margin-bottom: 8px; }
.logout-btn { font-size: 13px; color: #ff4d4f; cursor: pointer; }
.main-content { margin-left: 220px; flex: 1; padding: 24px; min-height: 100vh; }
</style>




