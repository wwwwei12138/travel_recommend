<!-- src/views/ImageRecognize.vue -->
<template>
  <div class="image-recognize">
    <Header title="拍照识景" :showBack="true" />

    <div class="container">
      <!-- 图片上传区域 -->
      <div class="upload-area" @click="triggerFileInput">
        <input
          type="file"
          ref="fileInput"
          accept="image/jpeg,image/jpg,image/png"
          @change="handleImageSelect"
          style="display: none"
        />
        <div v-if="!previewImage" class="upload-placeholder">
          <div class="upload-icon"><Icon name="camera" :size="64" /></div>
          <p>点击选择图片</p>
          <p class="tips">支持 JPG、PNG 格式，最大 5MB</p>
        </div>
        <div v-else class="preview-area">
          <img :src="previewImage" alt="预览图片" @error="handlePreviewError" />
          <div class="reupload-btn" @click.stop="resetUpload">重新选择</div>
        </div>
      </div>

      <!-- 识别按钮（添加防抖） -->
      <button
        class="recognize-btn"
        @click="debouncedRecognize"
        :disabled="!previewImage || loading"
      >
        {{ loading ? "识别中..." : "开始识别" }}
      </button>

      <!-- 加载组件 -->
      <div class="loading-overlay" v-if="loading">
        <div class="loading-spinner"></div>
        <p class="loading-text">正在识别图片，请稍候...</p>
      </div>

      <!-- 识别结果（添加图片兜底） -->
      <div class="result-section" v-if="recognizeResults.length > 0">
        <div class="result-header">
          <h3><Icon name="camera" :size="16" /> 识别结果</h3>
          <span>共找到 {{ recognizeResults.length }} 个相关景点</span>
        </div>
        <div class="result-list">
          <div
            class="result-card"
            v-for="item in recognizeResults"
            :key="item.id"
            @click="goToDetail(item.id)"
          >
            <img
              :src="item.imageUrl"
              :alt="item.name"
              @error="handleImageError"
            />
            <div class="result-info">
              <h4>{{ item.name }}</h4>
              <p class="intro">{{ item.intro.substring(0, 50) }}...</p>
              <div class="confidence-bar">
                <div
                  class="bar"
                  :style="{ width: item.confidence * 100 + '%' }"
                ></div>
                <span>{{ (item.confidence * 100).toFixed(0) }}% 匹配</span>
              </div>
              <div class="tags">
                <span v-for="tag in item.tags.slice(0, 3)" :key="tag">{{
                  tag
                }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 无结果 -->
      <div
        class="no-result"
        v-else-if="recognized && recognizeResults.length === 0"
      >
        <div class="no-result-icon"><Icon name="search" :size="64" /></div>
        <p>未识别到相关景点</p>
        <p class="hint">请尝试上传更清晰的图片，或选择其他图片</p>
        <button class="retry-btn" @click="resetUpload">重新上传</button>
      </div>

      <!-- 初始提示 -->
      <div class="init-tip" v-else>
        <p><Icon name="scan" :size="16" /> 上传一张景点照片，AI 帮你识别是哪里</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from "vue";
import { useRouter } from "vue-router";
import Header from "@/components/Header.vue";
import {
  recByImage,
  saveImageHistory as apiSaveImageHistory,
} from "@/api/index.js";
import {
  debounce,
  handleImageError as imageErrorFallback,
  isOnline,
  addNetworkListener,
} from "@/utils/helpers.js";

// ==================== 接口配置（从 api/index.js 同步） ====================
// 注意：USE_MOCK 的值需要与 api/index.js 中的保持一致
// 当前 api/index.js 中 USE_MOCK = true，如需调用真实接口请改为 false
const USE_MOCK = true; // 此变量仅用于判断，实际调用由 api 函数内部处理

const router = useRouter();

// 响应式数据
const fileInput = ref(null);
const previewImage = ref("");
const selectedFile = ref(null);
const loading = ref(false);
const recognizeResults = ref([]);
const recognized = ref(false);

// 移除网络监听函数
let removeNetworkListener = null;

// ==================== 图片加载失败兜底 ====================
const handleImageError = (event) => {
  imageErrorFallback(event, "https://picsum.photos/id/20/400/300");
};

// 预览图加载失败兜底
const handlePreviewError = (event) => {
  event.target.src = "https://picsum.photos/id/20/400/300";
};

// ==================== 保存图片识别记录（根据 USE_MOCK 切换） ====================
const saveImageHistory = async (result) => {
  if (USE_MOCK) {
    // Mock 模式：保存到 localStorage
    const historyKey = "imageHistory";
    const historyStr = localStorage.getItem(historyKey);
    let historyList = historyStr ? JSON.parse(historyStr) : [];

    historyList.unshift({
      previewImage: previewImage.value,
      spotName: result.name,
      resultId: result.id,
      confidence: result.confidence,
      recognizedAt: new Date().toISOString(),
    });

    if (historyList.length > 20) {
      historyList = historyList.slice(0, 20);
    }

    localStorage.setItem(historyKey, JSON.stringify(historyList));
  } else {
    // 真实接口模式：调用后端 API
    try {
      await apiSaveImageHistory({
        previewImage: previewImage.value,
        spotName: result.name,
        resultId: result.id,
        confidence: result.confidence,
        recognizedAt: new Date().toISOString(),
      });
    } catch (error) {
      console.error("保存识别记录失败:", error);
    }
  }
};

// ==================== 触发文件选择 ====================
const triggerFileInput = () => {
  fileInput.value.click();
};

// ==================== 前端图片压缩 ====================
const compressImage = (file) => {
  return new Promise((resolve, reject) => {
    if (file.size < 500 * 1024) {
      resolve(file);
      return;
    }

    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = (e) => {
      const img = new Image();
      img.src = e.target.result;
      img.onload = () => {
        const canvas = document.createElement("canvas");
        let width = img.width;
        let height = img.height;

        const maxWidth = 1024;
        if (width > maxWidth) {
          height = (height * maxWidth) / width;
          width = maxWidth;
        }

        canvas.width = width;
        canvas.height = height;

        const ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0, width, height);

        canvas.toBlob(
          (blob) => {
            if (blob) {
              const compressedFile = new File([blob], file.name, {
                type: "image/jpeg",
                lastModified: Date.now(),
              });
              resolve(compressedFile);
            } else {
              reject(new Error("图片压缩失败"));
            }
          },
          "image/jpeg",
          0.7,
        );
      };
      img.onerror = () => {
        reject(new Error("图片加载失败"));
      };
    };
    reader.onerror = () => {
      reject(new Error("文件读取失败"));
    };
  });
};

// ==================== 处理图片选择 ====================
const handleImageSelect = async (e) => {
  const file = e.target.files[0];
  if (!file) return;

  if (!file.type.startsWith("image/")) {
    alert("请选择图片文件");
    return;
  }

  if (file.size > 10 * 1024 * 1024) {
    alert("图片大小不能超过 10MB");
    return;
  }

  const reader = new FileReader();
  reader.readAsDataURL(file);
  reader.onload = (e) => {
    previewImage.value = e.target.result;
  };

  selectedFile.value = file;
  recognizeResults.value = [];
  recognized.value = false;
};

// ==================== 重置上传 ====================
const resetUpload = () => {
  previewImage.value = "";
  selectedFile.value = null;
  recognizeResults.value = [];
  recognized.value = false;
  if (fileInput.value) {
    fileInput.value.value = "";
  }
};

// ==================== 执行识别（核心逻辑） ====================
const recognize = async () => {
  // 参数为空拦截
  if (!selectedFile.value) {
    alert("请先选择图片");
    return;
  }

  // 断网判断
  if (!isOnline()) {
    alert("网络连接失败，请检查网络后重试");
    return;
  }

  loading.value = true;
  recognized.value = true;

  try {
    const compressedFile = await compressImage(selectedFile.value);
    const formData = new FormData();
    formData.append("image", compressedFile);

    // recByImage 接口内部已根据 USE_MOCK 自动切换 Mock/真实接口
    const res = await recByImage(formData);

    if (res.success) {
      if (res.data.results && res.data.results.length > 0) {
        recognizeResults.value = res.data.results;
        // 保存识别记录（内部会根据 USE_MOCK 切换存储方式）
        await saveImageHistory(res.data.results[0]);
      } else {
        recognizeResults.value = [];
        alert("未识别到相关景点，请尝试其他图片");
      }
    } else {
      recognizeResults.value = [];
      alert(res.message || "识别失败，请重试");
    }
  } catch (error) {
    console.error("识别错误:", error);
    recognizeResults.value = [];

    if (!isOnline()) {
      alert("网络连接失败，请检查网络后重试");
    } else {
      alert("识别失败，请稍后重试");
    }
  } finally {
    loading.value = false;
  }
};

// 防抖包装（防止快速连续点击）
const debouncedRecognize = debounce(recognize, 500);

// ==================== 跳转到详情页 ====================
const goToDetail = (id) => {
  router.push(`/detail/${id}`);
};

// ==================== 网络状态监听 ====================
const handleOnline = () => {
  console.log("网络已连接");
};

const handleOffline = () => {
  alert("网络已断开，请检查网络连接");
};

onMounted(() => {
  removeNetworkListener = addNetworkListener(handleOnline, handleOffline);
});

onUnmounted(() => {
  if (removeNetworkListener) {
    removeNetworkListener();
  }
});
</script>

<style scoped>
/* 移动端自适应样式 */
.image-recognize {
  min-height: 100vh;
  background: #f5f7fa;
}

/* 使用 rem 适配移动端 */
html {
  font-size: 14px;
}

@media (min-width: 375px) {
  html {
    font-size: 15px;
  }
}

@media (min-width: 414px) {
  html {
    font-size: 16px;
  }
}

.container {
  padding: 1rem;
}

/* 上传区域 */
.upload-area {
  background: white;
  border-radius: 1.25rem;
  border: 2px dashed #ddd;
  margin-bottom: 1.25rem;
  cursor: pointer;
  overflow: hidden;
  transition: all 0.3s;
}

.upload-area:hover {
  border-color: #667eea;
  background: #f8f9ff;
}

.upload-placeholder {
  text-align: center;
  padding: 3rem 1.25rem;
}

.upload-icon {
  font-size: 4rem;
  margin-bottom: 1rem;
}

.upload-placeholder p {
  color: #666;
  margin: 0.5rem 0;
}

.tips {
  font-size: 0.75rem;
  color: #999;
}

.preview-area {
  position: relative;
}

.preview-area img {
  width: 100%;
  height: auto;
  display: block;
}

.reupload-btn {
  position: absolute;
  bottom: 1rem;
  right: 1rem;
  background: rgba(0, 0, 0, 0.6);
  color: white;
  padding: 0.5rem 1rem;
  border-radius: 1.25rem;
  font-size: 0.875rem;
  cursor: pointer;
}

/* 识别按钮 */
.recognize-btn {
  width: 100%;
  height: 3rem;
  border: none;
  border-radius: 1.5625rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-size: 1rem;
  font-weight: bold;
  cursor: pointer;
  margin-bottom: 1.5rem;
}

.recognize-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* 加载遮罩 */
.loading-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  justify-content: center;
  align-items: center;
  flex-direction: column;
  z-index: 1000;
}

.loading-spinner {
  width: 50px;
  height: 50px;
  border: 4px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.loading-text {
  color: white;
  margin-top: 16px;
  font-size: 14px;
}

/* 识别结果卡片 */
.result-section {
  background: white;
  border-radius: 1.25rem;
  padding: 1rem;
  margin-top: 1.25rem;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 1rem;
  padding-bottom: 0.75rem;
  border-bottom: 1px solid #eee;
}

.result-header h3 {
  font-size: 1.125rem;
  color: #333;
}

.result-header span {
  font-size: 0.75rem;
  color: #999;
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.result-card {
  display: flex;
  gap: 0.75rem;
  padding: 0.75rem;
  background: #f9f9f9;
  border-radius: 1rem;
  cursor: pointer;
}

.result-card:active {
  transform: scale(0.98);
}

.result-card img {
  width: 80px;
  height: 80px;
  border-radius: 0.75rem;
  object-fit: cover;
}

.result-info {
  flex: 1;
}

.result-info h4 {
  font-size: 1rem;
  margin-bottom: 0.25rem;
  color: #333;
}

.intro {
  font-size: 0.75rem;
  color: #666;
  margin-bottom: 0.5rem;
  line-height: 1.4;
}

.confidence-bar {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}

.confidence-bar .bar {
  width: 60%;
  height: 4px;
  background: linear-gradient(90deg, #667eea, #764ba2);
  border-radius: 2px;
}

.confidence-bar span {
  font-size: 0.75rem;
  color: #667eea;
  font-weight: bold;
}

.tags {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.tags span {
  font-size: 0.625rem;
  color: #667eea;
  background: #f0f0ff;
  padding: 0.125rem 0.5rem;
  border-radius: 0.625rem;
}

/* 无结果 */
.no-result {
  text-align: center;
  padding: 3rem 1.25rem;
  background: white;
  border-radius: 1.25rem;
  margin-top: 1.25rem;
}

.no-result-icon {
  font-size: 4rem;
  margin-bottom: 1rem;
}

.no-result p {
  color: #666;
  margin: 0.5rem 0;
}

.hint {
  font-size: 0.75rem;
  color: #999;
}

.retry-btn {
  margin-top: 1.25rem;
  padding: 0.625rem 1.5rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 1.5625rem;
  font-size: 0.875rem;
  cursor: pointer;
}

/* 初始提示 */
.init-tip {
  text-align: center;
  padding: 5rem 1.25rem;
  color: #999;
}

.init-tip p {
  font-size: 0.875rem;
}
</style>
