<!-- <template>
  <footer class="bg-gray-800 text-white p-4 mt-auto">
    <p class="text-center">&copy; 2025 KilimoCompass</p>
  </footer>
</template> -->

<template>
  <footer class="bg-green-50 mt-12 border-t border-green-100">
    <div class="max-w-4xl mx-auto px-4 py-3">
      <div class="flex flex-col items-center gap-2 text-xs text-green-700">
        <!-- Links -->
        <div class="flex gap-4 opacity-70 hover:opacity-100 transition">
          <a href="#" class="hover:text-green-900">Privacy Policy</a>
          <a href="#" class="hover:text-green-900">Terms of Service</a>
        </div>

        <!-- Copyright -->
        <p class="text-center opacity-70">
          &copy; {{ new Date().getFullYear() }} Kilimocompass. All rights reserved.
        </p>
      </div>
    </div>
  </footer>
</template>

