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
        <Icon :name="isCollected ? 'heart' : 'heart_line'" :size="22" :color="isCollected ? '#e91e63' : '#999'" />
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
          <div class="rating"><Icon name="star" :size="16" color="#ff9800" /> {{ spotDetail.rating }}</div>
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
          <span class="icon"><Icon name="location" :size="18" /></span><span class="label">地址</span
          ><span class="value">{{ spotDetail.address }}</span>
        </div>
        <div class="info-item">
          <span class="icon"><Icon name="clock" :size="18" /></span><span class="label">开放时间</span
          ><span class="value">{{ spotDetail.openingHours }}</span>
        </div>
      </div>

      <!-- 景点介绍卡片 -->
      <div class="intro-card">
        <h3><Icon name="tag" :size="18" /> 景点介绍</h3>
        <p>{{ spotDetail.intro }}</p>
      </div>

      <!-- 路线推荐（带图片） -->
      <div class="route-card">
        <h3><Icon name="route" :size="18" /> 推荐路线</h3>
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
        <h3><Icon name="food" :size="18" /> 周边美食</h3>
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
          <h3><Icon name="comment" :size="18" /> 用户评论</h3>
          <div class="add-comment-btn" @click="showCommentModal = true">
            <Icon name="edit" :size="14" /> 写评论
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
                  ><Icon name="like" :size="14" /> {{ comment.likes || 0 }}</span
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
        <Icon :name="isCollected ? 'heart' : 'heart_line'" :size="18" :color="isCollected ? '#e91e63' : '#666'" /> {{ isCollected ? "已收藏" : "收藏" }}
      </button>
      <button class="history-btn" @click="saveToHistory"><Icon name="history" :size="18" /> 保存到历史</button>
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
import {
  getSpotDetail,
  addFavorite,
  removeFavorite,
  addComment,
  likeComment as apiLikeComment,
  replyComment,
  addRoute,
  addFood,
  saveViewHistory,
} from "@/api/index.js";
import { useUserStore } from "@/stores/user";

// ==================== 接口配置（从 api/index.js 同步） ====================
// 注意：USE_MOCK 的值需要与 api/index.js 中的保持一致
// 当前 api/index.js 中 USE_MOCK = true，如需调用真实接口请改为 false
const USE_MOCK = true; // 此变量仅用于判断，实际调用由 api 函数内部处理

const route = useRoute();
const router = useRouter();
const userStore = useUserStore();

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

// ==================== 登录检查方法 ====================
const checkLogin = (actionName = "执行此操作") => {
  if (!userStore.isLoggedIn) {
    alert(`请先登录后再${actionName}`);
    router.push("/login");
    return false;
  }
  return true;
};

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

// 默认路线图片（仅用于图片缺失时的占位）
const getDefaultRouteImage = (idx) => {
  const defaultImages = [
    "https://picsum.photos/id/104/200/150",
    "https://picsum.photos/id/135/200/150",
    "https://picsum.photos/id/96/200/150",
    "https://picsum.photos/id/49/200/150",
  ];
  return defaultImages[idx % defaultImages.length];
};

// ==================== 默认数据（后备数据，接口失败时使用） ====================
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

// ==================== 添加路线（调用接口或 localStorage） ====================
const submitRoute = async () => {
  if (!checkLogin("添加路线")) {
    return;
  }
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

  if (USE_MOCK) {
    // Mock 模式：保存到 localStorage
    if (!spotDetail.value.routes) spotDetail.value.routes = [];
    spotDetail.value.routes.push(newRouteItem);
    saveDetailToLocal();
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await addRoute(spotDetail.value.id, newRouteItem);
      if (res.success) {
        // 刷新路线列表
        await loadDetail();
        alert("添加路线成功");
      } else {
        alert(res.message || "添加失败，请重试");
      }
    } catch (error) {
      console.error("添加路线失败:", error);
      alert("添加失败，请重试");
    }
  }

  newRoute.value = {
    title: "",
    desc: "",
    duration: "",
    icon: "🚶",
    imageUrl: "",
  };
  showAddRouteModal.value = false;
};

// ==================== 添加美食（调用接口或 localStorage） ====================
const submitFood = async () => {
  if (!checkLogin("添加美食")) {
    return;
  }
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

  if (USE_MOCK) {
    // Mock 模式：保存到 localStorage
    if (!spotDetail.value.foods) spotDetail.value.foods = [];
    spotDetail.value.foods.push(newFoodItem);
    saveDetailToLocal();
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await addFood(spotDetail.value.id, newFoodItem);
      if (res.success) {
        await loadDetail();
        alert("添加美食成功");
      } else {
        alert(res.message || "添加失败，请重试");
      }
    } catch (error) {
      console.error("添加美食失败:", error);
      alert("添加失败，请重试");
    }
  }

  newFood.value = { name: "", price: "", desc: "", imageUrl: "" };
  showAddFoodModal.value = false;
};

// ==================== 添加评论（调用接口或 localStorage） ====================
const submitComment = async () => {
  if (!checkLogin("发表评论")) {
    return;
  }
  if (!newComment.value.content) {
    alert("请填写评论内容");
    return;
  }

  const currentUser = userStore.userInfo || {};
  const newCommentItem = {
    user: currentUser.nickname || currentUser.username || "游客",
    avatar: currentUser.avatar || "https://picsum.photos/id/40/40/40",
    rating: newComment.value.rating,
    content: newComment.value.content,
    images: [...newComment.value.images],
    date: new Date().toISOString().slice(0, 10),
    likes: 0,
    reply: null,
  };

  if (USE_MOCK) {
    // Mock 模式：保存到 localStorage
    if (!spotDetail.value.comments) spotDetail.value.comments = [];
    spotDetail.value.comments.unshift(newCommentItem);
    spotDetail.value.reviews = spotDetail.value.comments.length;
    saveDetailToLocal();
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await addComment(
        spotDetail.value.id,
        newComment.value.content,
        newComment.value.rating,
        newComment.value.images,
      );
      if (res.success) {
        await loadDetail();
        alert("评论成功");
      } else {
        alert(res.message || "评论失败，请重试");
      }
    } catch (error) {
      console.error("发表评论失败:", error);
      alert("评论失败，请重试");
    }
  }

  newComment.value = { rating: 5, content: "", images: [] };
  showCommentModal.value = false;
};

// ==================== 点赞评论（调用接口或 localStorage） ====================
const likeComment = async (idx) => {
  if (!checkLogin("点赞")) {
    return;
  }

  if (USE_MOCK) {
    // Mock 模式：保存到 localStorage
    if (spotDetail.value.comments[idx]) {
      spotDetail.value.comments[idx].likes =
        (spotDetail.value.comments[idx].likes || 0) + 1;
      saveDetailToLocal();
    }
  } else {
    // 真实接口模式：调用后端 API
    try {
      const commentId = spotDetail.value.comments[idx].id;
      const res = await apiLikeComment(commentId);
      if (res.success) {
        spotDetail.value.comments[idx].likes =
          (spotDetail.value.comments[idx].likes || 0) + 1;
      } else {
        alert(res.message || "点赞失败，请重试");
      }
    } catch (error) {
      console.error("点赞失败:", error);
      alert("点赞失败，请重试");
    }
  }
};

// ==================== 回复评论（调用接口或 localStorage） ====================
const submitReply = async () => {
  if (!checkLogin("回复评论")) {
    return;
  }
  if (!replyContent.value) {
    alert("请输入回复内容");
    return;
  }

  if (USE_MOCK) {
    // Mock 模式：保存到 localStorage
    if (
      currentReplyIndex.value >= 0 &&
      spotDetail.value.comments[currentReplyIndex.value]
    ) {
      spotDetail.value.comments[currentReplyIndex.value].reply =
        replyContent.value;
      saveDetailToLocal();
    }
  } else {
    // 真实接口模式：调用后端 API
    try {
      const commentId = spotDetail.value.comments[currentReplyIndex.value].id;
      const res = await replyComment(commentId, replyContent.value);
      if (res.success) {
        spotDetail.value.comments[currentReplyIndex.value].reply =
          replyContent.value;
      } else {
        alert(res.message || "回复失败，请重试");
      }
    } catch (error) {
      console.error("回复失败:", error);
      alert("回复失败，请重试");
    }
  }

  showReplyModalFlag.value = false;
  replyContent.value = "";
  currentReplyIndex.value = -1;
};

// ==================== 保存用户添加的数据到 localStorage ====================
const saveDetailToLocal = () => {
  const key = `spot_detail_${spotDetail.value.id}`;
  localStorage.setItem(key, JSON.stringify(spotDetail.value));
};

// ==================== 加载景点详情（优先接口，失败用默认数据） ====================
const loadDetail = async () => {
  const id = route.params.id;
  if (!id) return;

  loading.value = true;
  try {
    // 优先调用后端接口
    const res = await getSpotDetail(id);

    if (res.code === 200 && res.data) {
      // 接口返回成功，使用接口数据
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
    } else {
      // 接口返回失败，使用默认数据
      console.log("接口返回失败，使用默认数据");
      spotDetail.value = {
        id: Number(id),
        name: "故宫博物院",
        intro: "北京故宫博物院，又称紫禁城，是明清两代的皇家宫殿...",
        tags: ["历史建筑", "文化遗产", "博物馆"],
        rating: 4.8,
        reviews: 12580,
        imageUrl: "https://picsum.photos/id/104/800/400",
        address: "北京市东城区景山前街4号",
        openingHours: "08:30-17:00（周一闭馆）",
        price: 60,
        routes: getDefaultRoutes(),
        foods: getDefaultFoods(),
        comments: getDefaultComments(),
      };
    }

    // Mock 模式下检查本地是否有用户添加的数据（路线、美食、评论）
    if (USE_MOCK) {
      const localData = localStorage.getItem(`spot_detail_${id}`);
      if (localData) {
        const userData = JSON.parse(localData);
        if (userData.routes && userData.routes.length > 0) {
          spotDetail.value.routes = userData.routes;
        }
        if (userData.foods && userData.foods.length > 0) {
          spotDetail.value.foods = userData.foods;
        }
        if (userData.comments && userData.comments.length > 0) {
          spotDetail.value.comments = userData.comments;
        }
      }
    }

    saveToHistory();
    checkCollectStatus();
  } catch (error) {
    console.error("加载详情失败:", error);
    // 接口异常，使用默认数据
    spotDetail.value = {
      id: Number(id),
      name: "故宫博物院",
      intro: "北京故宫博物院，又称紫禁城，是明清两代的皇家宫殿...",
      tags: ["历史建筑", "文化遗产", "博物馆"],
      rating: 4.8,
      reviews: 12580,
      imageUrl: "https://picsum.photos/id/104/800/400",
      address: "北京市东城区景山前街4号",
      openingHours: "08:30-17:00（周一闭馆）",
      price: 60,
      routes: getDefaultRoutes(),
      foods: getDefaultFoods(),
      comments: getDefaultComments(),
    };
    saveToHistory();
    checkCollectStatus();
  } finally {
    loading.value = false;
  }
};

// ==================== 保存浏览历史（调用接口或 localStorage） ====================
const saveToHistory = async () => {
  if (!spotDetail.value) return;

  if (USE_MOCK) {
    // Mock 模式：保存到 localStorage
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
  } else {
    // 真实接口模式：调用后端 API
    try {
      await saveViewHistory(spotDetail.value.id);
    } catch (error) {
      console.error("保存浏览历史失败:", error);
    }
  }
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

// ==================== 切换收藏（调用接口或 localStorage） ====================
const toggleCollect = async () => {
  if (!checkLogin("收藏景点")) {
    return;
  }

  if (USE_MOCK) {
    // Mock 模式：保存到 localStorage
    const collectStr = localStorage.getItem("collectedSpots");
    let collectList = collectStr ? JSON.parse(collectStr) : [];
    if (isCollected.value) {
      collectList = collectList.filter(
        (item) => item.id !== spotDetail.value.id,
      );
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
  } else {
    // 真实接口模式：调用后端 API
    try {
      if (isCollected.value) {
        const res = await removeFavorite(spotDetail.value.id);
        if (res.success) {
          isCollected.value = false;
          alert("已取消收藏");
        } else {
          alert(res.message || "取消收藏失败");
        }
      } else {
        const res = await addFavorite(spotDetail.value.id);
        if (res.success) {
          isCollected.value = true;
          alert("收藏成功");
        } else {
          alert(res.message || "收藏失败");
        }
      }
    } catch (error) {
      console.error("收藏操作失败:", error);
      alert("操作失败，请重试");
    }
  }
};

// ==================== 回复评论弹窗 ====================
const showReplyModal = (idx) => {
  currentReplyIndex.value = idx;
  replyContent.value = "";
  showReplyModalFlag.value = true;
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
/* 样式部分保持不变，与原来完全相同 */
.detail {
  min-height: 100vh;
  background: #f5f7fa;
  padding-bottom: 80px;
}

/* 头部导航 */
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: white;
  border-bottom: 1px solid #eee;
  position: sticky;
  top: 0;
  z-index: 10;
}
.back-btn {
  font-size: 16px;
  cursor: pointer;
  padding: 8px;
}
.header h2 {
  font-size: 18px;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.collect-btn {
  font-size: 22px;
  cursor: pointer;
  padding: 8px;
}
.collect-btn.collected {
  color: #e91e63;
}

/* 图片区域 */
.image-slider img {
  width: 100%;
  height: 250px;
  object-fit: cover;
}
.container {
  padding: 16px;
}

/* 信息卡片 */
.info-card {
  background: white;
  border-radius: 16px;
  padding: 16px;
  margin-bottom: 12px;
}
.info-card h1 {
  font-size: 22px;
  margin-bottom: 12px;
}
.rating-row {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 12px;
}
.rating {
  color: #ff9800;
  font-size: 14px;
}
.reviews {
  color: #999;
  font-size: 13px;
}
.price {
  color: #e91e63;
  font-weight: bold;
}
.tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.tags span {
  font-size: 12px;
  color: #667eea;
  background: #f0f0ff;
  padding: 4px 12px;
  border-radius: 16px;
}
.info-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px solid #eee;
}
.info-item:last-child {
  border-bottom: none;
}
.icon {
  font-size: 18px;
}
.label {
  font-size: 13px;
  color: #999;
  width: 60px;
}
.value {
  font-size: 13px;
  color: #333;
  flex: 1;
}

/* 介绍卡片 */
.intro-card {
  background: white;
  border-radius: 16px;
  padding: 16px;
  margin-bottom: 12px;
}
.intro-card h3 {
  font-size: 16px;
  margin-bottom: 12px;
}
.intro-card p {
  font-size: 14px;
  color: #666;
  line-height: 1.6;
}

/* 路线推荐 */
.route-card,
.food-card {
  background: white;
  border-radius: 16px;
  padding: 16px;
  margin-bottom: 12px;
}
.route-card h3,
.food-card h3,
.comments-card h3 {
  font-size: 16px;
  margin-bottom: 12px;
}
.route-list,
.food-list {
  margin-bottom: 12px;
}
.route-item,
.food-item {
  display: flex;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid #eee;
}
.route-item:last-child,
.food-item:last-child {
  border-bottom: none;
}

/* 路线图片 */
.route-image {
  position: relative;
  width: 80px;
  height: 80px;
  flex-shrink: 0;
}
.route-image img {
  width: 100%;
  height: 100%;
  border-radius: 12px;
  object-fit: cover;
}
.route-icon-overlay {
  position: absolute;
  bottom: 4px;
  right: 4px;
  width: 24px;
  height: 24px;
  background: rgba(0, 0, 0, 0.6);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  color: white;
}

.route-icon {
  font-size: 28px;
  min-width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0f0ff;
  border-radius: 12px;
}
.route-info,
.food-info {
  flex: 1;
}
.route-title,
.food-name {
  font-size: 15px;
  font-weight: bold;
  margin-bottom: 4px;
}
.route-desc,
.food-desc {
  font-size: 12px;
  color: #666;
  margin-bottom: 4px;
}
.route-duration,
.food-price {
  font-size: 11px;
  color: #999;
}
.food-item img {
  width: 70px;
  height: 70px;
  border-radius: 12px;
  object-fit: cover;
}
.add-route-btn,
.add-food-btn,
.add-comment-btn {
  text-align: center;
  padding: 10px;
  background: #f5f5f5;
  border-radius: 12px;
  font-size: 13px;
  color: #667eea;
  cursor: pointer;
  margin-top: 8px;
}

/* 评论卡片 */
.comments-card {
  background: white;
  border-radius: 16px;
  padding: 16px;
}
.comments-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.comment-list {
  max-height: 600px;
  overflow-y: auto;
}
.comment-item {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #eee;
}
.comment-item:last-child {
  border-bottom: none;
  margin-bottom: 0;
  padding-bottom: 0;
}
.comment-avatar img {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  object-fit: cover;
}
.comment-content {
  flex: 1;
}
.comment-header {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 6px;
}
.username {
  font-size: 14px;
  font-weight: bold;
  color: #333;
}
.comment-rating {
  font-size: 12px;
  color: #ff9800;
}
.date {
  font-size: 11px;
  color: #999;
}
.comment-content p {
  font-size: 13px;
  color: #666;
  line-height: 1.5;
}
.comment-images {
  display: flex;
  gap: 8px;
  margin-top: 10px;
  flex-wrap: wrap;
}
.comment-images img {
  width: 80px;
  height: 80px;
  border-radius: 8px;
  object-fit: cover;
  cursor: pointer;
}
.comment-reply {
  background: #f5f5f5;
  padding: 8px 12px;
  border-radius: 12px;
  margin-top: 10px;
  font-size: 12px;
}
.reply-label {
  color: #667eea;
  font-weight: bold;
}
.comment-actions {
  display: flex;
  gap: 16px;
  margin-top: 10px;
}
.like-btn,
.reply-btn {
  font-size: 12px;
  color: #999;
  cursor: pointer;
}
.like-btn:hover {
  color: #e91e63;
}
.reply-btn:hover {
  color: #667eea;
}

/* 底部操作栏 */
.bottom-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  display: flex;
  gap: 16px;
  padding: 12px 20px;
  background: white;
  box-shadow: 0 -2px 10px rgba(0, 0, 0, 0.1);
}
.bottom-bar .collect-btn,
.bottom-bar .history-btn {
  flex: 1;
  height: 48px;
  border: none;
  border-radius: 24px;
  font-size: 15px;
  font-weight: bold;
  cursor: pointer;
}
.bottom-bar .collect-btn {
  background: #f5f5f5;
  color: #333;
}
.bottom-bar .collect-btn.collected {
  background: #ffebee;
  color: #e91e63;
}
.bottom-bar .history-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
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
  width: 40px;
  height: 40px;
  border: 3px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
.loading-overlay p {
  color: white;
  margin-top: 12px;
}

/* 弹窗样式 */
.modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}
.modal-content {
  width: 90%;
  max-width: 400px;
  max-height: 80vh;
  background: white;
  border-radius: 20px;
  overflow-y: auto;
}
.modal-title {
  text-align: center;
  padding: 20px 20px 0;
  font-size: 18px;
  font-weight: bold;
}
.modal-body {
  padding: 20px;
}
.form-group {
  margin-bottom: 16px;
}
.form-group label {
  display: block;
  font-size: 14px;
  margin-bottom: 6px;
  color: #333;
  font-weight: bold;
}
.form-group input,
.form-group textarea {
  width: 100%;
  padding: 10px;
  border: 1px solid #ddd;
  border-radius: 12px;
  font-size: 14px;
  outline: none;
}
.form-group input:focus,
.form-group textarea:focus {
  border-color: #667eea;
}
.rating-input {
  display: flex;
  gap: 4px;
  font-size: 28px;
}
.rating-input span {
  cursor: pointer;
  color: #ddd;
}
.rating-input span.active {
  color: #ff9800;
}
.image-upload-area {
  background: #f5f5f5;
  border: 1px dashed #ddd;
  border-radius: 12px;
  padding: 16px;
  text-align: center;
  cursor: pointer;
}
.upload-placeholder {
  font-size: 14px;
  color: #999;
}
.image-preview-list {
  display: flex;
  gap: 8px;
  margin-top: 10px;
  flex-wrap: wrap;
}
.preview-item {
  position: relative;
  width: 80px;
  height: 80px;
}
.preview-item img {
  width: 100%;
  height: 100%;
  border-radius: 8px;
  object-fit: cover;
}
.remove-img {
  position: absolute;
  top: -8px;
  right: -8px;
  width: 20px;
  height: 20px;
  background: #e91e63;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  cursor: pointer;
}
.modal-buttons {
  display: flex;
  border-top: 1px solid #eee;
}
.cancel-btn,
.confirm-btn {
  flex: 1;
  padding: 14px;
  border: none;
  background: white;
  font-size: 16px;
  cursor: pointer;
}
.cancel-btn {
  color: #999;
  border-right: 1px solid #eee;
}
.confirm-btn {
  color: #667eea;
  font-weight: bold;
}

/* 图片预览大图 */
.image-preview-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.9);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1100;
}
.image-preview-modal img {
  max-width: 90%;
  max-height: 90%;
  border-radius: 12px;
}
</style>
