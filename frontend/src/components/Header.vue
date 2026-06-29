<template>
  <div class="header">
    <div class="header-left" @click="goBack" v-if="showBack">
      <Icon name="back" :size="16" /> 返回
    </div>
    <div class="header-title">{{ title }}</div>
    <div class="header-right" @click="goToProfile" v-if="showUser">
      <span class="user-icon"><Icon :name="userStore.isLoggedIn ? 'user' : 'logout'" :size="20" /></span>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from "vue-router";
import { useUserStore } from "@/stores/user";
import Icon from "@/components/Icon.vue";

const props = defineProps({
  title: {
    type: String,
    default: "景点推荐",
  },
  showBack: {
    type: Boolean,
    default: false,
  },
  showUser: {
    type: Boolean,
    default: true,
  },
});

const router = useRouter();
const userStore = useUserStore();

const goBack = () => {
  router.back();
};

const goToProfile = () => {
  if (userStore.isLoggedIn) {
    router.push("/profile");
  } else {
    router.push("/login");
  }
};
</script>

<style scoped>
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 56px;
  padding: 0 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  position: sticky;
  top: 0;
  z-index: 100;
}
.header-left {
  cursor: pointer;
  font-size: 16px;
  width: 60px;
  flex-shrink: 0;
  white-space: nowrap;
  display: flex;
  align-items: center;
  gap: 4px;
}
.header-title {
  font-size: 18px;
  font-weight: bold;
  flex: 1;
  text-align: center;
}
.header-right {
  width: 40px;
  text-align: right;
  cursor: pointer;
  flex-shrink: 0;
}
.user-icon {
  font-size: 20px;
}
</style>