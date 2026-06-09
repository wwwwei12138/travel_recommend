// src/directives/imageFallback.js
import { handleImageError } from "@/utils/helpers.js";

export default {
  mounted(el, binding) {
    const fallbackUrl = binding.value || "https://picsum.photos/id/20/400/300";
    el.addEventListener("error", () => {
      handleImageError({ target: el }, fallbackUrl);
    });
  },
};
