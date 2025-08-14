<template>
  <section class="bg-green-50 py-12">
    <div class="max-w-2xl mx-auto px-4 text-center">
      <h1 class="text-3xl md:text-4xl font-bold text-gray-900">
        Find Your Perfect Plant
      </h1>
      <p class="mt-2 text-green-700">
        Select your location to get personalized recommendations.
      </p>

      <form @submit.prevent="getRecommendations" class="mt-6 space-y-4">
        <!-- County selection -->
        <select
          v-model="selectedCounty"
          class="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-green-500"
        >
          <option value="">Select County</option>
          <option v-for="county in locations" :key="county.county" :value="county.county">
            {{ county.county }}
          </option>
        </select>

        <!-- Town selection -->
        <select
          v-model="selectedTown"
          :disabled="!selectedCounty"
          class="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-green-500"
        >
          <option value="">Select Town</option>
          <option
            v-for="town in filteredTowns"
            :key="town"
            :value="town"
          >
            {{ town }}
          </option>
        </select>

        <button
          type="submit"
          class="w-full bg-green-600 text-white py-2 rounded-md hover:bg-green-700 transition"
        >
          Get Recommendations
        </button>
      </form>
    </div>
  </section>
</template>

<script setup>
import { ref, computed } from "vue";
import { locations } from "~/data/location.js"; // Your location.js file

const selectedCounty = ref("");
const selectedTown = ref("");

const filteredTowns = computed(() => {
  const countyData = locations.find(c => c.county === selectedCounty.value);
  return countyData ? countyData.towns : [];
});

const getRecommendations = () => {
  console.log("County:", selectedCounty.value);
  console.log("Town:", selectedTown.value);
  // Add your API or logic here
};
</script>
