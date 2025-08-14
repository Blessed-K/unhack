<!-- <template>
  <header class="bg-gray-800 text-white p-4">
    <h1 class="text-xl font-bold">KilimoCompass</h1>
  </header>
</template> -->

<template>
  <header class="bg-white shadow">
    <div class="container mx-auto px-4 py-3 flex items-center justify-between">
      <!-- Logo -->
      <NuxtLink to="/" class="flex items-center gap-2">
        <img src="/logo.svg" alt="Logo" class="h-8 w-8">
        <span class="font-bold text-xl text-green-700">Kilimocompass</span>
      </NuxtLink>

      <!-- Navigation -->
      <nav class="flex gap-6">
        <NuxtLink to="/" class="text-gray-700 hover:text-green-600">Home</NuxtLink>
        <NuxtLink to="/plants" class="text-gray-700 hover:text-green-600">Plants</NuxtLink>
        <!-- <NuxtLink to="/about" class="text-gray-700 hover:text-green-600">About</NuxtLink> -->
      </nav>
    </div>
  </header>
</template>
