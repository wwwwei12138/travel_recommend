import { createApp } from "vue";
import App from "./App.vue";
import router from "./router";
import { createPinia } from "pinia";
import "./styles/common.css";
import imageFallback from "@/directives/imageFallback.js";
import Icon from "@/components/Icon.vue";

const app = createApp(App);
const pinia = createPinia();

app.use(pinia); // 注册 Pinia
app.use(router);
app.directive("image-fallback", imageFallback);
app.component("Icon", Icon); // 全局注册图标组件
app.mount("#app");
