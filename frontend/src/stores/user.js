import { defineStore } from "pinia";

export const useUserStore = defineStore("user", {
  state: () => ({
    token: localStorage.getItem("token") || "",
    userInfo: JSON.parse(localStorage.getItem("userInfo") || "null"),
    isLoggedIn: !!localStorage.getItem("token"),
  }),

  actions: {
    // 登录
    login(userData, token) {
      this.token = token;
      this.userInfo = userData;
      this.isLoggedIn = true;
      localStorage.setItem("token", token);
      localStorage.setItem("userInfo", JSON.stringify(userData));
    },

    // 登出
    logout() {
      this.token = "";
      this.userInfo = null;
      this.isLoggedIn = false;
      localStorage.removeItem("token");
      localStorage.removeItem("userInfo");
    },

    // 更新用户信息
    updateUserInfo(userInfo) {
      this.userInfo = userInfo;
      localStorage.setItem("userInfo", JSON.stringify(userInfo));
    },
  },
});
