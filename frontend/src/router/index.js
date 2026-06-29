import { createRouter, createWebHistory } from "vue-router";
import { useUserStore } from "@/stores/user";

// ==================== 路由配置 ====================
const routes = [
  {
    path: "/",
    name: "Home",
    component: () => import("@/views/Home.vue"),
    meta: {
      title: "首页",
      requiresAuth: false,
    },
  },
  {
    path: "/image-recognize",
    name: "ImageRecognize",
    component: () => import("@/views/ImageRecognize.vue"),
    meta: {
      title: "拍照识景",
      requiresAuth: false,
    },
  },
  {
    path: "/text-recommend",
    name: "TextRecommend",
    component: () => import("@/views/TextRecommend.vue"),
    meta: {
      title: "文本推荐",
      requiresAuth: false,
    },
  },
  {
    path: "/detail/:id",
    name: "Detail",
    component: () => import("@/views/Detail.vue"),
    meta: {
      title: "景点详情",
      requiresAuth: false,
    },
  },
  {
    path: "/history",
    name: "History",
    component: () => import("@/views/History.vue"),
    meta: {
      title: "历史记录",
      requiresAuth: true,
    },
  },
  {
    path: "/login",
    name: "Login",
    component: () => import("@/views/Login.vue"),
    meta: {
      title: "登录",
      requiresAuth: false,
    },
  },
  {
    path: "/profile",
    name: "Userprofile",
    component: () => import("@/views/Userprofile.vue"),
    meta: {
      title: "个人中心",
    },
  },
  {
    path: "/settings",
    name: "Settings",
    component: () => import("@/views/Settings.vue"),
    meta: {
      title: "设置",
      requiresAuth: true,
    },
  },
  // ==================== 管理后台 ====================
  {
    path: "/admin/login",
    name: "AdminLogin",
    component: () => import("@/views/admin/AdminLogin.vue"),
    meta: { title: "管理登录", requiresAuth: false },
  },
  {
    path: "/admin",
    redirect: "/admin/dashboard",
    component: () => import("@/views/admin/AdminLayout.vue"),
    meta: { requiresAuth: false },
    children: [
      { path: "dashboard", name: "AdminDashboard", component: () => import("@/views/admin/AdminDashboard.vue"), meta: { title: "管理概览" } },
      { path: "users", name: "AdminUsers", component: () => import("@/views/admin/AdminUsers.vue"), meta: { title: "用户管理" } },
      { path: "spots", name: "AdminSpots", component: () => import("@/views/admin/AdminSpots.vue"), meta: { title: "景点管理" } },
      { path: "comments", name: "AdminComments", component: () => import("@/views/admin/AdminComments.vue"), meta: { title: "评论审核" } },
      { path: "logs", name: "AdminLogs", component: () => import("@/views/admin/AdminLogs.vue"), meta: { title: "操作日志" } },
    ],
  },
];

// ==================== 创建路由实例 ====================
const router = createRouter({
  history: createWebHistory(),
  routes,
  // 滚动行为：切换路由后滚动到顶部
  scrollBehavior(to, from, savedPosition) {
    // 如果浏览器支持 savedPosition（前进/后退导航），使用它恢复位置
    if (savedPosition) {
      return savedPosition;
    }
    // 从详情页返回首页时，保留首页的滚动位置（通过 keep-alive 保持）
    if (from.name === "Detail" && to.name === "Home") {
      return false; // false 表示不改变滚动位置，由 keep-alive 维持原状
    }
    // 其他情况滚动到顶部
    return { top: 0 };
  },
});

// ==================== 路由守卫 ====================
// 全局前置守卫：认证检查
router.beforeEach((to, from) => {
  const userStore = useUserStore();

  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} | 景点推荐系统`;
  }

  // 需要登录验证的页面
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    // 跳转到登录页，并携带重定向地址
    return {
      path: "/login",
      query: { redirect: to.fullPath },
    };
  }

  // 已登录用户访问登录页时，重定向到首页
  if (to.path === "/login" && userStore.isLoggedIn) {
    return {
      path: "/",
    };
  }

  // 允许访问
  return true;
});

// 全局后置守卫：页面访问日志（可选）
router.afterEach((to, from) => {
  console.log(`路由跳转: ${from.path} -> ${to.path}`);
});

// ==================== 路由错误处理 ====================
router.onError((error) => {
  console.error("路由错误:", error);
});

export default router;


