<template>
  <section class="bg-green-50 py-12">
    <div class="max-w-2xl mx-auto px-4 text-center">
      <h1 class="text-3xl md:text-4xl font-bold text-gray-900">
        Find Your Perfect Plant
      </h1>
      <p class="mt-2 text-green-700">
        Answer a few questions to get personalized plant recommendations for your home.
      </p>

      <form @submit.prevent="getRecommendations" class="mt-6 space-y-4">
        <!-- County -->
        <select
          v-model="selectedCounty"
          class="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-green-500"
        >
          <option value="">Select County</option>
          <option v-for="county in counties" :key="county" :value="county">
            {{ county }}
          </option>
        </select>

        <!-- Sub-county -->
        <select
          v-model="selectedSubCounty"
          :disabled="!selectedCounty"
          class="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-green-500 disabled:opacity-50"
        >
          <option value="">Select Sub-county</option>
          <option v-for="sub in subCounties" :key="sub" :value="sub">
            {{ sub }}
          </option>
        </select>

        <!-- Ward -->
        <select
          v-model="selectedWard"
          :disabled="!selectedSubCounty"
          class="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-green-500 disabled:opacity-50"
        >
          <option value="">Select Ward</option>
          <option v-for="ward in wards" :key="ward" :value="ward">
            {{ ward }}
          </option>
        </select>

        <!-- Village -->
        <select
          v-model="selectedVillage"
          :disabled="!selectedWard"
          class="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-green-500 disabled:opacity-50"
        >
          <option value="">Select Village</option>
          <option v-for="village in villages" :key="village" :value="village">
            {{ village }}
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
import { ref, computed } from 'vue';
import locations from '~/data/location.js';

const selectedCounty = ref('');
const selectedSubCounty = ref('');
const selectedWard = ref('');
const selectedVillage = ref('');

const counties = Object.keys(locations);

const subCounties = computed(() =>
  selectedCounty.value ? Object.keys(locations[selectedCounty.value]) : []
);

const wards = computed(() =>
  selectedCounty.value && selectedSubCounty.value
    ? Object.keys(locations[selectedCounty.value][selectedSubCounty.value])
    : []
);

const villages = computed(() =>
  selectedCounty.value && selectedSubCounty.value && selectedWard.value
    ? locations[selectedCounty.value][selectedSubCounty.value][selectedWard.value]
    : []
);

const getRecommendations = () => {
  console.log("Fetching recommendations for:", {
    county: selectedCounty.value,
    subCounty: selectedSubCounty.value,
    ward: selectedWard.value,
    village: selectedVillage.value
  });
};
</script>
