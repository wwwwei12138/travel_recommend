import { createApp } from "vue";
import App from "./App.vue";
import router from "./router";
import "./styles/common.css";
import imageFallback from "@/directives/imageFallback.js";

const app = createApp(App);
app.directive("image-fallback", imageFallback);
app.use(router).mount("#app");
