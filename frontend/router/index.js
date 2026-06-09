import { createRouter, createWebHistory } from "vue-router";

const routes = [
  {
    path: "/",
    name: "Home",
    component: () => import("@/views/Home.vue"),
  },
  {
    path: "/image-recognize",
    name: "ImageRecognize",
    component: () => import("@/views/ImageRecognize.vue"),
  },
  {
    path: "/text-recommend",
    name: "TextRecommend",
    component: () => import("@/views/TextRecommend.vue"),
  },
  {
    path: "/detail/:id",
    name: "Detail",
    component: () => import("@/views/Detail.vue"),
  },
  {
    path: "/history",
    name: "History",
    component: () => import("@/views/History.vue"),
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;
