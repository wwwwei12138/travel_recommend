<template>
  <div class="detail" v-if="spotDetail">
    <!-- 顶部导航 -->
    <div class="header">
      <div class="back-btn" @click="goBack">← 返回</div>
      <h2>{{ spotDetail.name }}</h2>
      <div
        class="collect-btn"
        @click="toggleCollect"
        :class="{ collected: isCollected }"
      >
        {{ isCollected ? "❤️" : "🤍" }}
      </div>
    </div>

    <!-- 图片轮播区域 -->
    <div class="image-slider">
      <img
        :src="spotDetail.imageUrl"
        :alt="spotDetail.name"
        @error="handleImageError"
      />
    </div>

    <div class="container">
      <!-- 基本信息卡片 -->
      <div class="info-card">
        <h1>{{ spotDetail.name }}</h1>
        <div class="rating-row">
          <div class="rating">⭐ {{ spotDetail.rating }}</div>
          <div class="reviews">{{ spotDetail.reviews }}条评论</div>
          <div class="price">
            {{ spotDetail.price === 0 ? "免费" : "¥" + spotDetail.price }}
          </div>
        </div>
        <div class="tags">
          <span v-for="tag in spotDetail.tags" :key="tag">{{ tag }}</span>
        </div>
      </div>

      <!-- 地址信息卡片 -->
      <div class="info-card">
        <div class="info-item">
          <span class="icon">📍</span><span class="label">地址</span
          ><span class="value">{{ spotDetail.address }}</span>
        </div>
        <div class="info-item">
          <span class="icon">🕐</span><span class="label">开放时间</span
          ><span class="value">{{ spotDetail.openingHours }}</span>
        </div>
      </div>

      <!-- 景点介绍卡片 -->
      <div class="intro-card">
        <h3>🏷️ 景点介绍</h3>
        <p>{{ spotDetail.intro }}</p>
      </div>

      <!-- 路线推荐（带图片） -->
      <div class="route-card">
        <h3>🚗 推荐路线</h3>
        <div class="route-list">
          <div
            class="route-item"
            v-for="(route, idx) in spotDetail.routes"
            :key="idx"
          >
            <div class="route-image">
              <img
                :src="route.imageUrl || getDefaultRouteImage(idx)"
                :alt="route.title"
                @error="handleImageError"
              />
              <div class="route-icon-overlay">{{ route.icon }}</div>
            </div>
            <div class="route-info">
              <div class="route-title">{{ route.title }}</div>
              <div class="route-desc">{{ route.desc }}</div>
              <div class="route-duration">⏱️ {{ route.duration }}</div>
            </div>
          </div>
        </div>
        <div class="add-route-btn" @click="showAddRouteModal = true">
          + 添加路线推荐
        </div>
      </div>

      <!-- 美食推荐 -->
      <div class="food-card">
        <h3>🍜 周边美食</h3>
        <div class="food-list">
          <div
            class="food-item"
            v-for="(food, idx) in spotDetail.foods"
            :key="idx"
          >
            <img
              :src="food.imageUrl"
              :alt="food.name"
              @error="handleImageError"
            />
            <div class="food-info">
              <div class="food-name">{{ food.name }}</div>
              <div class="food-price">💰 {{ food.price }}</div>
              <div class="food-desc">{{ food.desc }}</div>
            </div>
          </div>
        </div>
        <div class="add-food-btn" @click="showAddFoodModal = true">
          + 添加美食推荐
        </div>
      </div>

      <!-- 用户评论 -->
      <div class="comments-card">
        <div class="comments-header">
          <h3>💬 用户评论</h3>
          <div class="add-comment-btn" @click="showCommentModal = true">
            ✍️ 写评论
          </div>
        </div>
        <div class="comment-list">
          <div
            class="comment-item"
            v-for="(comment, idx) in spotDetail.comments"
            :key="idx"
          >
            <div class="comment-avatar">
              <img
                :src="
                  comment.avatar || `https://picsum.photos/id/${idx + 30}/40/40`
                "
                alt=""
              />
            </div>
            <div class="comment-content">
              <div class="comment-header">
                <span class="username">{{ comment.user }}</span>
                <span class="comment-rating">⭐ {{ comment.rating }}</span>
                <span class="date">{{ comment.date }}</span>
              </div>
              <p>{{ comment.content }}</p>
              <div
                class="comment-images"
                v-if="comment.images && comment.images.length > 0"
              >
                <img
                  v-for="(img, imgIdx) in comment.images"
                  :key="imgIdx"
                  :src="img"
                  alt="评论图片"
                  @click="previewImage(img)"
                />
              </div>
              <div class="comment-reply" v-if="comment.reply">
                <span class="reply-label">商家回复：</span
                ><span>{{ comment.reply }}</span>
              </div>
              <div class="comment-actions">
                <span class="like-btn" @click="likeComment(idx)"
                  >👍 {{ comment.likes || 0 }}</span
                >
                <span class="reply-btn" @click="showReplyModal(idx)">回复</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 底部操作栏 -->
    <div class="bottom-bar">
      <button
        class="collect-btn"
        @click="toggleCollect"
        :class="{ collected: isCollected }"
      >
        {{ isCollected ? "❤️ 已收藏" : "🤍 收藏" }}
      </button>
      <button class="history-btn" @click="saveToHistory">📝 保存到历史</button>
    </div>

    <!-- 加载组件 -->
    <div class="loading-overlay" v-if="loading">
      <div class="loading-spinner"></div>
      <p>加载中...</p>
    </div>

    <!-- 写评论弹窗 -->
    <div
      class="modal"
      v-if="showCommentModal"
      @click.self="showCommentModal = false"
    >
      <div class="modal-content">
        <div class="modal-title">发表评论</div>
        <div class="modal-body">
          <div class="form-group">
            <label>评分</label>
            <div class="rating-input">
              <span
                v-for="s in 5"
                :key="s"
                @click="newComment.rating = s"
                :class="{ active: s <= newComment.rating }"
                >⭐</span
              >
            </div>
          </div>
          <div class="form-group">
            <label>评论内容</label
            ><textarea
              v-model="newComment.content"
              rows="4"
              placeholder="说说你的游玩体验..."
            ></textarea>
          </div>
          <div class="form-group">
            <label>上传图片</label>
            <div class="image-upload-area" @click="triggerImageUpload">
              <input
                type="file"
                ref="commentImageInput"
                accept="image/*"
                multiple
                @change="handleCommentImages"
                style="display: none"
              />
              <div class="upload-placeholder">📷 点击上传图片（最多3张）</div>
            </div>
            <div class="image-preview-list" v-if="newComment.images.length > 0">
              <div
                class="preview-item"
                v-for="(img, idx) in newComment.images"
                :key="idx"
              >
                <img :src="img" alt="预览" /><span
                  class="remove-img"
                  @click="removeCommentImage(idx)"
                  >×</span
                >
              </div>
            </div>
          </div>
        </div>
        <div class="modal-buttons">
          <button class="cancel-btn" @click="showCommentModal = false">
            取消</button
          ><button class="confirm-btn" @click="submitComment">提交</button>
        </div>
      </div>
    </div>

    <!-- 添加路线弹窗 -->
    <div
      class="modal"
      v-if="showAddRouteModal"
      @click.self="showAddRouteModal = false"
    >
      <div class="modal-content">
        <div class="modal-title">添加路线推荐</div>
        <div class="modal-body">
          <div class="form-group">
            <label>路线名称</label
            ><input
              type="text"
              v-model="newRoute.title"
              placeholder="如：一日精华游"
            />
          </div>
          <div class="form-group">
            <label>路线描述</label
            ><textarea
              v-model="newRoute.desc"
              rows="3"
              placeholder="描述路线详情..."
            ></textarea>
          </div>
          <div class="form-group">
            <label>预计时长</label
            ><input
              type="text"
              v-model="newRoute.duration"
              placeholder="如：约3-4小时"
            />
          </div>
          <div class="form-group">
            <label>路线图片</label>
            <div class="image-upload-area" @click="triggerRouteImageUpload">
              <input
                type="file"
                ref="routeImageInput"
                accept="image/*"
                @change="handleRouteImage"
                style="display: none"
              />
              <div class="upload-placeholder">📷 点击上传路线图片</div>
            </div>
            <div class="image-preview-list" v-if="newRoute.imageUrl">
              <div class="preview-item">
                <img :src="newRoute.imageUrl" alt="预览" /><span
                  class="remove-img"
                  @click="newRoute.imageUrl = ''"
                  >×</span
                >
              </div>
            </div>
          </div>
        </div>
        <div class="modal-buttons">
          <button class="cancel-btn" @click="showAddRouteModal = false">
            取消</button
          ><button class="confirm-btn" @click="submitRoute">添加</button>
        </div>
      </div>
    </div>

    <!-- 添加美食弹窗 -->
    <div
      class="modal"
      v-if="showAddFoodModal"
      @click.self="showAddFoodModal = false"
    >
      <div class="modal-content">
        <div class="modal-title">添加美食推荐</div>
        <div class="modal-body">
          <div class="form-group">
            <label>美食名称</label
            ><input
              type="text"
              v-model="newFood.name"
              placeholder="如：老北京炸酱面"
            />
          </div>
          <div class="form-group">
            <label>价格</label
            ><input
              type="text"
              v-model="newFood.price"
              placeholder="如：¥35/人"
            />
          </div>
          <div class="form-group">
            <label>简介</label
            ><textarea
              v-model="newFood.desc"
              rows="2"
              placeholder="简单介绍..."
            ></textarea>
          </div>
          <div class="form-group">
            <label>美食图片</label>
            <div class="image-upload-area" @click="triggerFoodImageUpload">
              <input
                type="file"
                ref="foodImageInput"
                accept="image/*"
                @change="handleFoodImage"
                style="display: none"
              />
              <div class="upload-placeholder">📷 点击上传图片</div>
            </div>
            <div class="image-preview-list" v-if="newFood.imageUrl">
              <div class="preview-item">
                <img :src="newFood.imageUrl" alt="预览" /><span
                  class="remove-img"
                  @click="newFood.imageUrl = ''"
                  >×</span
                >
              </div>
            </div>
          </div>
        </div>
        <div class="modal-buttons">
          <button class="cancel-btn" @click="showAddFoodModal = false">
            取消</button
          ><button class="confirm-btn" @click="submitFood">添加</button>
        </div>
      </div>
    </div>

    <!-- 回复弹窗 -->
    <div
      class="modal"
      v-if="showReplyModalFlag"
      @click.self="showReplyModalFlag = false"
    >
      <div class="modal-content">
        <div class="modal-title">回复评论</div>
        <div class="modal-body">
          <textarea
            v-model="replyContent"
            rows="4"
            placeholder="输入回复内容..."
          ></textarea>
        </div>
        <div class="modal-buttons">
          <button class="cancel-btn" @click="showReplyModalFlag = false">
            取消</button
          ><button class="confirm-btn" @click="submitReply">回复</button>
        </div>
      </div>
    </div>

    <!-- 图片预览大图 -->
    <div
      class="image-preview-modal"
      v-if="previewImageUrl"
      @click.self="previewImageUrl = null"
    >
      <img :src="previewImageUrl" alt="预览" @click.stop />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { getSpotDetail } from "@/api/index.js";

const route = useRoute();
const router = useRouter();

const spotDetail = ref(null);
const loading = ref(false);
const isCollected = ref(false);

// 弹窗状态
const showCommentModal = ref(false);
const showAddRouteModal = ref(false);
const showAddFoodModal = ref(false);
const showReplyModalFlag = ref(false);
const currentReplyIndex = ref(-1);
const replyContent = ref("");
const previewImageUrl = ref(null);

// 新评论数据
const newComment = ref({ rating: 5, content: "", images: [] });
// 新路线数据
const newRoute = ref({
  title: "",
  desc: "",
  duration: "",
  icon: "🚶",
  imageUrl: "",
});
// 新美食数据
const newFood = ref({ name: "", price: "", desc: "", imageUrl: "" });

// 文件上传引用
const commentImageInput = ref(null);
const foodImageInput = ref(null);
const routeImageInput = ref(null);

// ==================== 图片处理 ====================
const handleImageError = (event) => {
  event.target.src =
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='400' height='300' viewBox='0 0 400 300'%3E%3Crect width='400' height='300' fill='%23667eea'/%3E%3Ctext x='50%25' y='50%25' text-anchor='middle' dy='.3em' fill='white' font-size='20'%3E🏞️%3C/text%3E%3C/svg%3E";
};

const previewImage = (url) => {
  previewImageUrl.value = url;
};

const triggerImageUpload = () => {
  commentImageInput.value.click();
};
const triggerFoodImageUpload = () => {
  foodImageInput.value.click();
};
const triggerRouteImageUpload = () => {
  routeImageInput.value.click();
};

const handleCommentImages = (e) => {
  const files = Array.from(e.target.files);
  const remaining = 3 - newComment.value.images.length;
  files.slice(0, remaining).forEach((file) => {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = (e) => {
      newComment.value.images.push(e.target.result);
    };
  });
  e.target.value = "";
};

const removeCommentImage = (idx) => {
  newComment.value.images.splice(idx, 1);
};

const handleFoodImage = (e) => {
  const file = e.target.files[0];
  if (file) {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = (e) => {
      newFood.value.imageUrl = e.target.result;
    };
  }
  e.target.value = "";
};

const handleRouteImage = (e) => {
  const file = e.target.files[0];
  if (file) {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = (e) => {
      newRoute.value.imageUrl = e.target.result;
    };
  }
  e.target.value = "";
};

// 默认路线图片
const getDefaultRouteImage = (idx) => {
  const defaultImages = [
    "https://picsum.photos/id/104/200/150",
    "https://picsum.photos/id/135/200/150",
    "https://picsum.photos/id/96/200/150",
    "https://picsum.photos/id/49/200/150",
  ];
  return defaultImages[idx % defaultImages.length];
};

// ==================== 添加路线 ====================
const submitRoute = () => {
  if (!newRoute.value.title) {
    alert("请填写路线名称");
    return;
  }
  const newRouteItem = {
    icon: "🚗",
    title: newRoute.value.title,
    desc: newRoute.value.desc || "暂无详细描述",
    duration: newRoute.value.duration || "未知",
    imageUrl:
      newRoute.value.imageUrl ||
      getDefaultRouteImage(spotDetail.value.routes?.length || 0),
  };
  if (!spotDetail.value.routes) spotDetail.value.routes = [];
  spotDetail.value.routes.push(newRouteItem);
  saveDetailToLocal();
  newRoute.value = {
    title: "",
    desc: "",
    duration: "",
    icon: "🚶",
    imageUrl: "",
  };
  showAddRouteModal.value = false;
};

// ==================== 添加美食 ====================
const submitFood = () => {
  if (!newFood.value.name) {
    alert("请填写美食名称");
    return;
  }
  const newFoodItem = {
    name: newFood.value.name,
    price: newFood.value.price || "未知",
    desc: newFood.value.desc || "暂无介绍",
    imageUrl: newFood.value.imageUrl || "https://picsum.photos/id/30/400/300",
  };
  if (!spotDetail.value.foods) spotDetail.value.foods = [];
  spotDetail.value.foods.push(newFoodItem);
  saveDetailToLocal();
  newFood.value = { name: "", price: "", desc: "", imageUrl: "" };
  showAddFoodModal.value = false;
};

// ==================== 添加评论 ====================
const submitComment = () => {
  if (!newComment.value.content) {
    alert("请填写评论内容");
    return;
  }
  const newCommentItem = {
    user: "游客",
    avatar: "https://picsum.photos/id/40/40/40",
    rating: newComment.value.rating,
    content: newComment.value.content,
    images: [...newComment.value.images],
    date: new Date().toISOString().slice(0, 10),
    likes: 0,
    reply: null,
  };
  if (!spotDetail.value.comments) spotDetail.value.comments = [];
  spotDetail.value.comments.unshift(newCommentItem);
  spotDetail.value.reviews = spotDetail.value.comments.length;
  saveDetailToLocal();
  newComment.value = { rating: 5, content: "", images: [] };
  showCommentModal.value = false;
};

// ==================== 点赞评论 ====================
const likeComment = (idx) => {
  if (spotDetail.value.comments[idx]) {
    spotDetail.value.comments[idx].likes =
      (spotDetail.value.comments[idx].likes || 0) + 1;
    saveDetailToLocal();
  }
};

// ==================== 回复评论 ====================
const showReplyModal = (idx) => {
  currentReplyIndex.value = idx;
  replyContent.value = "";
  showReplyModalFlag.value = true;
};

const submitReply = () => {
  if (!replyContent.value) {
    alert("请输入回复内容");
    return;
  }
  if (
    currentReplyIndex.value >= 0 &&
    spotDetail.value.comments[currentReplyIndex.value]
  ) {
    spotDetail.value.comments[currentReplyIndex.value].reply =
      replyContent.value;
    saveDetailToLocal();
  }
  showReplyModalFlag.value = false;
  replyContent.value = "";
  currentReplyIndex.value = -1;
};

// ==================== 本地存储（保存用户添加的数据） ====================
const saveDetailToLocal = () => {
  const key = `spot_detail_${spotDetail.value.id}`;
  localStorage.setItem(key, JSON.stringify(spotDetail.value));
};

// ==================== 默认数据（仅当接口未返回时作为后备） ====================
const getDefaultRoutes = () => [
  {
    icon: "🚶",
    title: "经典半日游",
    desc: "南门→太和殿→珍宝馆→御花园→神武门",
    duration: "约3-4小时",
    imageUrl: "https://picsum.photos/id/104/200/150",
  },
  {
    icon: "🚗",
    title: "全景一日游",
    desc: "午门→三大殿→乾清宫→坤宁宫→御花园→东六宫→珍宝馆",
    duration: "约6-8小时",
    imageUrl: "https://picsum.photos/id/135/200/150",
  },
];

const getDefaultFoods = () => [
  {
    name: "故宫角楼咖啡",
    price: "¥40-60",
    desc: "网红打卡地，宫廷风格咖啡馆",
    imageUrl: "https://picsum.photos/id/30/400/300",
  },
  {
    name: "冰窖餐厅",
    price: "¥50-80",
    desc: "古代冰窖改造的特色餐厅",
    imageUrl: "https://picsum.photos/id/31/400/300",
  },
];

const getDefaultComments = () => [
  {
    user: "旅游达人小王",
    avatar: "",
    rating: 5,
    content: "非常震撼！建议花一整天时间慢慢逛。",
    date: "2024-05-20",
    likes: 15,
    reply: "感谢您的评价，欢迎再来！",
    images: [],
  },
  {
    user: "爱吃的小李",
    avatar: "",
    rating: 4,
    content: "景色很美，就是人有点多，记得提前预约门票。",
    date: "2024-05-15",
    likes: 8,
    reply: null,
    images: [],
  },
  {
    user: "摄影爱好者",
    avatar: "",
    rating: 5,
    content: "拍照圣地！每一个角落都能出片。",
    date: "2024-05-10",
    likes: 22,
    reply: "期待您的大片分享！",
    images: [],
  },
];

// ==================== 加载景点详情（直接调用接口） ====================
const loadDetail = async () => {
  const id = route.params.id;
  if (!id) return;

  loading.value = true;
  try {
    const res = await getSpotDetail(id);
    if (res.success && res.data) {
      spotDetail.value = res.data;

      // 如果接口没有返回 routes/foods/comments，使用默认值
      if (!spotDetail.value.routes || spotDetail.value.routes.length === 0) {
        spotDetail.value.routes = getDefaultRoutes();
      }
      if (!spotDetail.value.foods || spotDetail.value.foods.length === 0) {
        spotDetail.value.foods = getDefaultFoods();
      }
      if (
        !spotDetail.value.comments ||
        spotDetail.value.comments.length === 0
      ) {
        spotDetail.value.comments = getDefaultComments();
      }

      saveToHistory();
      checkCollectStatus();
    } else {
      alert(res.message || "加载失败");
    }
  } catch (error) {
    console.error("加载详情失败:", error);
    alert("加载失败，请重试");
  } finally {
    loading.value = false;
  }
};

// ==================== 保存到浏览历史 ====================
const saveToHistory = () => {
  if (!spotDetail.value) return;
  const historyKey = "viewHistory";
  const historyStr = localStorage.getItem(historyKey);
  let historyList = historyStr ? JSON.parse(historyStr) : [];
  historyList = historyList.filter((item) => item.id !== spotDetail.value.id);
  historyList.unshift({
    id: spotDetail.value.id,
    name: spotDetail.value.name,
    imageUrl: spotDetail.value.imageUrl,
    rating: spotDetail.value.rating,
    viewedAt: new Date().toISOString(),
  });
  if (historyList.length > 50) historyList = historyList.slice(0, 50);
  localStorage.setItem(historyKey, JSON.stringify(historyList));
};

// ==================== 检查收藏状态 ====================
const checkCollectStatus = () => {
  const collectStr = localStorage.getItem("collectedSpots");
  if (collectStr) {
    const collectList = JSON.parse(collectStr);
    isCollected.value = collectList.some(
      (item) => item.id === spotDetail.value.id,
    );
  }
};

// ==================== 切换收藏 ====================
const toggleCollect = () => {
  const collectStr = localStorage.getItem("collectedSpots");
  let collectList = collectStr ? JSON.parse(collectStr) : [];
  if (isCollected.value) {
    collectList = collectList.filter((item) => item.id !== spotDetail.value.id);
    isCollected.value = false;
  } else {
    collectList.unshift({
      id: spotDetail.value.id,
      name: spotDetail.value.name,
      imageUrl: spotDetail.value.imageUrl,
      rating: spotDetail.value.rating,
      collectedAt: new Date().toISOString(),
    });
    isCollected.value = true;
  }
  localStorage.setItem("collectedSpots", JSON.stringify(collectList));
};

// ==================== 返回上一页 ====================
const goBack = () => {
  router.back();
};

onMounted(() => {
  loadDetail();
});
</script>

<style scoped>
/* 你的原有样式保持不变 */
.detail {
  min-height: 100vh;
  background: #f5f7fa;
  padding-bottom: 80px;
}

/* ... 其余样式保持不变 ... */
</style>
