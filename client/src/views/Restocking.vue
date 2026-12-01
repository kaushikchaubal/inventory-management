<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budget') }}: {{ currencySymbol }}{{ budget.toLocaleString() }}</h3>
        </div>
        <input
          v-model.number="budget"
          type="range"
          min="0"
          :max="maxBudget"
          step="1000"
          class="budget-slider"
          :aria-label="t('restocking.budget')"
        />
        <div class="slider-scale">
          <span>{{ currencySymbol }}0</span>
          <span>{{ currencySymbol }}{{ maxBudget.toLocaleString() }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ budget.toLocaleString() }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.totalSpend') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ totalSpend.toLocaleString() }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ remaining.toLocaleString() }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.leadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: orderLeadTime }) }}</div>
        </div>
      </div>

      <div v-if="orderResult" class="confirmation" role="status">
        <strong>{{ t('restocking.successTitle') }}</strong>
        <span>{{ t('restocking.orderNumber') }}: {{ orderResult.order_number }}</span>
        <span>{{ t('restocking.expectedDelivery') }}: {{ formatDate(orderResult.expected_delivery) }}</span>
        <router-link to="/orders" class="confirmation-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="error" role="alert">{{ submitError }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ recommendations.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="recommendations.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          {{ t('restocking.empty') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rec in recommendations" :key="rec.item_sku">
                <td><strong>{{ rec.item_sku }}</strong></td>
                <td>{{ translateProductName(rec.item_name) }}</td>
                <td>
                  <span :class="['badge', rec.trend]">{{ t(`trends.${rec.trend}`) }}</span>
                </td>
                <td>{{ rec.quantity.toLocaleString() }}</td>
                <td>{{ currencySymbol }}{{ rec.unit_cost.toLocaleString() }}</td>
                <td><strong>{{ currencySymbol }}{{ rec.lineTotal.toLocaleString() }}</strong></td>
                <td>{{ rec.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

// Round to cents so greedy budget comparisons are not thrown off by float noise
const toCents = (n) => Math.round(n * 100) / 100

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const currencySymbol = computed(() => (currentCurrency.value === 'JPY' ? '¥' : '$'))

    const forecasts = ref([])
    const loading = ref(true)
    const error = ref(null)
    const budget = ref(0)
    const submitting = ref(false)
    const submitError = ref(null)
    const orderResult = ref(null)

    // Items worth restocking: demand is rising and forecast exceeds stock on hand.
    // Quantity is the full shortfall; ranked by growth ratio (highest first).
    const candidates = computed(() => {
      return forecasts.value
        .filter(f => f.trend === 'increasing')
        .map(f => ({
          ...f,
          quantity: f.forecasted_demand - f.quantity_on_hand,
          // Guard against division by zero when current demand is 0
          growth: f.current_demand > 0 ? f.forecasted_demand / f.current_demand : Infinity
        }))
        .filter(f => f.quantity > 0)
        .sort((a, b) => b.growth - a.growth)
        .map(f => ({ ...f, lineTotal: toCents(f.quantity * f.unit_cost) }))
    })

    // Slider max: cost of buying every candidate, rounded up to the next 1000
    // (at least 1000 so the slider is never degenerate).
    const maxBudget = computed(() => {
      const total = candidates.value.reduce((sum, c) => sum + c.lineTotal, 0)
      return Math.max(1000, Math.ceil(total / 1000) * 1000)
    })

    // Greedy selection in rank order: take an item only if its full line total
    // fits in what is left; otherwise skip it and keep trying lower-ranked items.
    const recommendations = computed(() => {
      let left = budget.value
      const picked = []
      for (const c of candidates.value) {
        if (c.lineTotal <= left) {
          picked.push(c)
          left = toCents(left - c.lineTotal)
        }
      }
      return picked
    })

    const totalSpend = computed(() =>
      toCents(recommendations.value.reduce((sum, r) => sum + r.lineTotal, 0))
    )
    const remaining = computed(() => toCents(budget.value - totalSpend.value))
    // An order ships when its slowest item arrives
    const orderLeadTime = computed(() =>
      recommendations.value.reduce((max, r) => Math.max(max, r.lead_time_days), 0)
    )

    const formatDate = (dateString) => {
      const d = new Date(dateString)
      if (isNaN(d.getTime())) return dateString
      return d.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    const loadForecasts = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()
        // Start at half of the max so the page opens with a meaningful partial selection
        budget.value = Math.floor(maxBudget.value / 2 / 1000) * 1000
      } catch (err) {
        error.value = t('restocking.loadError') + ': ' + err.message
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (recommendations.value.length === 0 || submitting.value) return
      submitting.value = true
      submitError.value = null
      orderResult.value = null
      try {
        // Server computes price and lead time itself; send only SKU + quantity
        orderResult.value = await api.createRestockOrder({
          budget: budget.value,
          items: recommendations.value.map(r => ({ item_sku: r.item_sku, quantity: r.quantity }))
        })
      } catch (err) {
        // Prefer the server's explanation (e.g. over budget) over the generic axios message
        submitError.value = err.response?.data?.detail || t('restocking.submitError')
        if (typeof submitError.value !== 'string') {
          submitError.value = JSON.stringify(submitError.value)
        }
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t,
      currencySymbol,
      loading,
      error,
      budget,
      maxBudget,
      recommendations,
      totalSpend,
      remaining,
      orderLeadTime,
      submitting,
      submitError,
      orderResult,
      formatDate,
      placeOrder,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding-bottom: 1.25rem;
}

.budget-slider {
  width: 100%;
  accent-color: #0f172a;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 8px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.confirmation {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1rem;
  padding: 1rem 1.25rem;
  margin-bottom: 1.5rem;
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 10px;
  color: #166534;
}

.confirmation-link {
  margin-left: auto;
  color: #2563eb;
  font-weight: 500;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}
</style>
