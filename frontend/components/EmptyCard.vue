<template>
  <div class="empty-card">
    <div class="empty-icon">{{ icon }}</div>
    <div class="empty-text">{{ text }}</div>
  </div>
</template>

<script setup>
defineProps({
  icon: {
    type: String,
    default: "🏝️",
  },
  text: {
    type: String,
    default: "暂无数据",
  },
});
</script>

<style scoped>
.empty-card {
  text-align: center;
  padding: 60px 20px;
  background: white;
  border-radius: 12px;
}
.empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
}
.empty-text {
  font-size: 14px;
  color: #999;
}
</style>
