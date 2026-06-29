<template>
  <div class="login">
    <div class="login-container" key="login-container">
      <!-- 左侧装饰区 -->
      <div class="login-decoration">
        <div class="decoration-content">
          <div class="travel-icon"><Icon name="plane" :size="36" /></div>
          <h1>景点推荐</h1>
          <p>发现身边的美好风景</p>
          <div class="feature-list">
            <div class="feature-item">
              <span class="feature-icon"><Icon name="image" :size="24" /></span>
              <span>热门景点推荐</span>
            </div>
            <div class="feature-item">
              <span class="feature-icon"><Icon name="search" :size="24" /></span>
              <span>AI智能识别</span>
            </div>
            <div class="feature-item">
              <span class="feature-icon"><Icon name="edit" :size="24" /></span>
              <span>真实用户评价</span>
            </div>
            <div class="feature-item">
              <span class="feature-icon"><Icon name="heart" :size="24" color="#e91e63" /></span>
              <span>收藏精彩瞬间</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧表单区 -->
      <div class="login-form" key="login-form-container">
        <div class="form-header">
          <h2>{{ isLoginMode ? "欢迎回来" : "创建账号" }}</h2>
          <p>
            {{
              isLoginMode ? "登录以继续探索精彩世界" : "加入我们，开启精彩旅程"
            }}
          </p>
        </div>

        <!-- 登录表单 -->
        <form v-show="isLoginMode" @submit.prevent="handleLogin">
          <div class="form-group">
            <label>用户名</label>
            <div class="input-wrapper">
              <span class="input-icon"><Icon name="user" :size="18" /></span>
              <input
                type="text"
                v-model="loginForm.username"
                placeholder="请输入用户名"
                required
              />
            </div>
          </div>

          <div class="form-group">
            <label>密码</label>
            <div class="input-wrapper">
              <span class="input-icon">🔒</span>
              <input
                type="password"
                v-model="loginForm.password"
                placeholder="请输入密码"
                required
                @keyup.enter="handleLogin"
              />
            </div>
          </div>

          <button type="submit" class="submit-btn" :disabled="loading">
            <span v-if="loading" class="loading-spinner-small"></span>
            {{ loading ? "登录中..." : "登录" }}
          </button>

          <div class="form-footer">
            <span>还没有账号？</span>
            <a @click="switchToRegister">立即注册</a>
          </div>

          <div class="demo-tip">
            <span>📢 演示账号：test / 123456</span>
          </div>
        </form>

        <!-- 注册表单 -->
        <form v-show="!isLoginMode" @submit.prevent="handleRegister">
          <div class="form-row">
            <div class="form-group half">
              <label>用户名 *</label>
              <div class="input-wrapper">
                <span class="input-icon"><Icon name="user" :size="18" /></span>
                <input
                  type="text"
                  v-model="registerForm.username"
                  placeholder="4-20位字母数字"
                  required
                />
              </div>
            </div>
            <div class="form-group half">
              <label>昵称</label>
              <div class="input-wrapper">
                <span class="input-icon"><Icon name="scan" :size="18" /></span>
                <input
                  type="text"
                  v-model="registerForm.nickname"
                  placeholder="如何称呼您"
                />
              </div>
            </div>
          </div>

          <div class="form-row">
            <div class="form-group half">
              <label>密码 *</label>
              <div class="input-wrapper">
                <span class="input-icon">🔒</span>
                <input
                  type="password"
                  v-model="registerForm.password"
                  placeholder="至少6位"
                  required
                />
              </div>
            </div>
            <div class="form-group half">
              <label>确认密码 *</label>
              <div class="input-wrapper">
                <span class="input-icon">✓</span>
                <input
                  type="password"
                  v-model="registerForm.confirmPassword"
                  placeholder="请再次输入"
                  required
                />
              </div>
            </div>
          </div>

          <div class="form-group">
            <label>邮箱（可选）</label>
            <div class="input-wrapper">
              <span class="input-icon">📧</span>
              <input
                type="email"
                v-model="registerForm.email"
                placeholder="your@email.com"
              />
            </div>
          </div>

          <button type="submit" class="submit-btn" :disabled="loading">
            <span v-if="loading" class="loading-spinner-small"></span>
            {{ loading ? "注册中..." : "注册" }}
          </button>

          <div class="form-footer">
            <span>已有账号？</span>
            <a @click="switchToLogin">去登录</a>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useUserStore } from "@/stores/user";
import { register, login } from "@/api/index.js";

// 注意：USE_MOCK 的值在 api/index.js 中定义
// 当前 USE_MOCK = true 时使用 localStorage 模拟
// USE_MOCK = false 时调用真实后端接口

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();

// 模式状态
const isLoginMode = ref(true);
const loading = ref(false);

// 登录表单
const loginForm = reactive({
  username: "",
  password: "",
});

// 注册表单
const registerForm = reactive({
  username: "",
  nickname: "",
  password: "",
  confirmPassword: "",
  email: "",
});

// 显示消息
const showMessage = (message, isError = false) => {
  alert(message);
};

// 切换到注册模式
const switchToRegister = () => {
  isLoginMode.value = false;
  loginForm.username = "";
  loginForm.password = "";
};

// 切换到登录模式
const switchToLogin = () => {
  isLoginMode.value = true;
  registerForm.username = "";
  registerForm.nickname = "";
  registerForm.password = "";
  registerForm.confirmPassword = "";
  registerForm.email = "";
};

// 登录处理 - 通过 API 接口（API内部根据USE_MOCK决定使用Mock还是真实接口）
const handleLogin = async () => {
  if (!loginForm.username || !loginForm.password) {
    showMessage("请填写用户名和密码");
    return;
  }

  loading.value = true;

  try {
    const res = await login({
      username: loginForm.username,
      password: loginForm.password,
    });

    if (res.success && res.data) {
      // 保存用户信息到 store
      userStore.login(res.data.user, res.data.token);
      showMessage("登录成功！");

      // 跳转首页（使用 router.push 避免页面刷新）
      const redirect = route.query.redirect || "/";
      router.push(redirect);
    } else {
      showMessage(res.message || "登录失败，请检查用户名和密码");
    }
  } catch (error) {
    console.error("登录失败:", error);
    showMessage("网络错误，请稍后重试");
  } finally {
    loading.value = false;
  }
};

// 注册处理 - 通过 API 接口（API内部根据USE_MOCK决定使用Mock还是真实接口）
const handleRegister = async () => {
  if (!registerForm.username || !registerForm.password) {
    showMessage("请填写用户名和密码");
    return;
  }

  const usernameRegex = /^[a-zA-Z0-9]{4,20}$/;
  if (!usernameRegex.test(registerForm.username)) {
    showMessage("用户名应为4-20位字母或数字");
    return;
  }

  if (registerForm.password.length < 6) {
    showMessage("密码长度不能少于6位");
    return;
  }

  if (registerForm.password !== registerForm.confirmPassword) {
    showMessage("两次输入的密码不一致");
    return;
  }

  if (registerForm.email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(registerForm.email)) {
      showMessage("请输入正确的邮箱格式");
      return;
    }
  }

  loading.value = true;

  try {
    const res = await register({
      username: registerForm.username,
      password: registerForm.password,
      nickname: registerForm.nickname || registerForm.username,
      email: registerForm.email || "",
    });

    if (res.success) {
      showMessage("注册成功！请登录");
      // 注册成功后，将用户名填入登录框并切换到登录模式
      loginForm.username = registerForm.username;
      switchToLogin();
    } else {
      showMessage(res.message || "注册失败，请重试");
    }
  } catch (error) {
    console.error("注册失败:", error);
    showMessage("网络错误，请稍后重试");
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
/* 样式保持不变 */
.login {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.login-container {
  display: flex;
  width: 100%;
  max-width: 1000px;
  background: white;
  border-radius: 24px;
  overflow: hidden;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.15);
}

.login-decoration {
  flex: 1;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 48px 32px;
  color: white;
  display: flex;
  flex-direction: column;
}

.decoration-content {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.travel-icon {
  font-size: 48px;
  margin-bottom: 24px;
}

.login-decoration h1 {
  font-size: 28px;
  margin-bottom: 8px;
}

.login-decoration p {
  font-size: 14px;
  opacity: 0.85;
  margin-bottom: 40px;
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-top: auto;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 14px;
  opacity: 0.9;
}

.feature-icon {
  font-size: 20px;
}

.login-form {
  flex: 1;
  padding: 48px 40px;
}

.form-header {
  text-align: center;
  margin-bottom: 32px;
}

.form-header h2 {
  font-size: 24px;
  color: #333;
  margin-bottom: 8px;
}

.form-header p {
  font-size: 14px;
  color: #666;
}

.form-group {
  margin-bottom: 20px;
}

.form-row {
  display: flex;
  gap: 16px;
  margin-bottom: 0;
}

.form-group.half {
  flex: 1;
}

.form-group label {
  display: block;
  font-size: 13px;
  color: #666;
  margin-bottom: 6px;
}

.input-wrapper {
  position: relative;
}

.input-icon {
  position: absolute;
  left: 14px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 16px;
  opacity: 0.6;
}

.input-wrapper input {
  width: 100%;
  padding: 12px 12px 12px 42px;
  border: 1px solid #e0e0e0;
  border-radius: 12px;
  font-size: 14px;
  outline: none;
  transition: all 0.3s;
  background: #f8f9fa;
}

.input-wrapper input:focus {
  border-color: #667eea;
  background: white;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.submit-btn {
  width: 100%;
  padding: 14px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 12px;
  font-size: 16px;
  font-weight: bold;
  cursor: pointer;
  transition:
    transform 0.2s,
    opacity 0.2s;
  margin-top: 8px;
}

.submit-btn:hover {
  transform: translateY(-1px);
  opacity: 0.95;
}

.submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
}

.form-footer {
  text-align: center;
  margin-top: 20px;
  font-size: 14px;
  color: #666;
}

.form-footer a {
  color: #667eea;
  cursor: pointer;
  margin-left: 4px;
  font-weight: bold;
}

.form-footer a:hover {
  text-decoration: underline;
}

.demo-tip {
  margin-top: 16px;
  padding: 10px;
  background: #f0f0ff;
  border-radius: 12px;
  text-align: center;
  font-size: 12px;
  color: #667eea;
}

.loading-spinner-small {
  display: inline-block;
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-right: 8px;
  vertical-align: middle;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 768px) {
  .login-container {
    flex-direction: column;
    max-width: 400px;
  }

  .login-decoration {
    display: none;
  }

  .login-form {
    padding: 32px 24px;
  }

  .form-row {
    flex-direction: column;
    gap: 0;
  }
}
</style>
