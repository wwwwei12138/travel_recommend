<template>
  <span class="icon-wrapper" :style="{ fontSize: size + 'px', color: color }" v-if="name">
    <IconifyIcon :icon="iconName" />
  </span>
  <span v-else class="icon-placeholder">?</span>
</template>

<script setup>
import { computed } from "vue";
import { Icon as IconifyIcon } from "@iconify/vue";

const props = defineProps({
  name: { type: String, default: "" },
  size: { type: [Number, String], default: 20 },
  color: { type: String, default: "" },
});

// Emoji → Remix Icon 映射表
const iconMap = {
  // 首页导航
  home: "ri-home-4-line",
  recommend: "ri-fire-line",
  history: "ri-history-line",
  user: "ri-user-line",
  logout: "ri-logout-box-line",
  search: "ri-search-line",
  camera: "ri-camera-line",
  ai: "ri-robot-2-line",
  star: "ri-star-fill",
  star_line: "ri-star-line",
  heart: "ri-heart-fill",
  heart_line: "ri-heart-line",
  edit: "ri-edit-line",
  delete: "ri-delete-bin-line",
  close: "ri-close-line",
  back: "ri-arrow-left-line",
  arrow_right: "ri-arrow-right-s-line",
  more: "ri-more-fill",
  add: "ri-add-line",
  
  // 景点详情
  location: "ri-map-pin-line",
  clock: "ri-time-line",
  tag: "ri-price-tag-3-line",
  route: "ri-road-map-line",
  food: "ri-restaurant-line",
  comment: "ri-chat-3-line",
  review: "ri-message-3-line",
  like: "ri-thumb-up-line",
  
  // 功能
  image: "ri-image-line",
  text: "ri-file-text-line",
  upload: "ri-upload-2-line",
  download: "ri-download-line",
  settings: "ri-settings-3-line",
  info: "ri-information-line",
  warning: "ri-alert-line",
  success: "ri-checkbox-circle-line",
  error: "ri-error-warning-line",
  loading: "ri-loader-2-line",
  refresh: "ri-refresh-line",
  clear: "ri-delete-back-line",
  empty: "ri-inbox-line",
  scan: "ri-qr-scan-line",
  share: "ri-share-line",
  
  // 天气/季节
  sun: "ri-sun-line",
  moon: "ri-moon-line",
  hot: "ri-fire-line",
  cold: "ri-snowy-line",
  
  // 交通
  walk: "ri-walk-line",
  bus: "ri-bus-line",
  train: "ri-train-line",
  plane: "ri-flight-takeoff-line",
  bike: "ri-bike-line",
  car: "ri-car-line",
  
  // 管理后台
  chart: "ri-bar-chart-2-line",
  group: "ri-group-line",
  map: "ri-map-2-line",
  message: "ri-chat-4-line",
  file_list: "ri-file-list-3-line",
  
  // 补充
  calendar: "ri-calendar-2-line",
  sparkle: "ri-sparkling-line",
  lightbulb: "ri-lightbulb-line",
  money: "ri-money-cny-box-line",
  photo: "ri-camera-fill",
  
  // 默认备用
  default: "ri-asterisk",
};

const iconName = computed(() => iconMap[props.name] || iconMap.default);
</script>

<style scoped>
.icon-wrapper {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  vertical-align: middle;
}
.icon-placeholder {
  display: inline-block;
  width: 20px;
  height: 20px;
  background: #eee;
  border-radius: 4px;
  text-align: center;
  line-height: 20px;
  font-size: 12px;
  color: #999;
}
</style>