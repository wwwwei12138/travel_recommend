// src/directives/imageFallback.js
import { handleImageError } from "@/utils/helpers.js";

export default {
  mounted(el, binding) {
    const fallbackUrl = binding.value || "https://picsum.photos/seed/fallback/400/300";
    el.addEventListener("error", () => {
      handleImageError({ target: el }, fallbackUrl);
    });
  },
};
