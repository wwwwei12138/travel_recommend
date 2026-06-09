// src/utils/helpers.js

// ==================== 防抖函数 ====================
// 防抖：在一定时间内，如果连续触发，只执行最后一次
// 适用场景：搜索输入、按钮点击、窗口resize
export const debounce = (fn, delay = 500) => {
  let timer = null;
  return function (...args) {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      fn.apply(this, args);
    }, delay);
  };
};

// ==================== 节流函数 ====================
// 节流：在一定时间内，只执行第一次
// 适用场景：滚动加载、按钮快速点击
export const throttle = (fn, delay = 500) => {
  let lastTime = 0;
  return function (...args) {
    const now = Date.now();
    if (now - lastTime >= delay) {
      lastTime = now;
      fn.apply(this, args);
    }
  };
};

// ==================== 图片加载失败兜底图 ====================
export const handleImageError = (
  event,
  fallbackUrl = "https://picsum.photos/id/20/400/300",
) => {
  const img = event.target;
  if (img.src !== fallbackUrl) {
    img.src = fallbackUrl;
  }
};

// ==================== 断网检测 ====================
export const isOnline = () => {
  return navigator.onLine;
};

// ==================== 添加断网监听 ====================
export const addNetworkListener = (onOnline, onOffline) => {
  window.addEventListener("online", onOnline);
  window.addEventListener("offline", onOffline);

  // 返回移除监听函数
  return () => {
    window.removeEventListener("online", onOnline);
    window.removeEventListener("offline", onOffline);
  };
};

// ==================== 参数空值校验 ====================
export const isEmpty = (value) => {
  if (value === null || value === undefined) return true;
  if (typeof value === "string") return value.trim() === "";
  if (Array.isArray(value)) return value.length === 0;
  if (typeof value === "object") return Object.keys(value).length === 0;
  return false;
};

// ==================== 校验并提示 ====================
export const validateParams = (params, rules, showAlert = true) => {
  for (const [field, value] of Object.entries(params)) {
    const rule = rules[field];
    if (rule && rule.required && isEmpty(value)) {
      if (showAlert) alert(rule.message || `${field}不能为空`);
      return false;
    }
  }
  return true;
};

// ==================== 格式化时间 ====================
export const formatTime = (timeStr) => {
  if (!timeStr) return "";
  const date = new Date(timeStr);
  const now = new Date();
  const diff = now - date;

  if (diff < 60000) return "刚刚";
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`;
  if (diff < 604800000) return `${Math.floor(diff / 86400000)}天前`;
  return `${date.getMonth() + 1}月${date.getDate()}日`;
};
