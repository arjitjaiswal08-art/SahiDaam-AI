import { createRouter, createWebHashHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import ScanView from '../views/ScanView.vue'
import ReviewView from '../views/ReviewView.vue'
import AnalysisView from '../views/AnalysisView.vue'
import PricesView from '../views/PricesView.vue'
import HistoryView from '../views/HistoryView.vue'
import AskAiView from '../views/AskAiView.vue'
import ProfileView from '../views/ProfileView.vue'
import GenerateBillView from '../views/GenerateBillView.vue'
import SharedInvoiceView from '../views/SharedInvoiceView.vue'

const routes = [
  { path: '/', name: 'home', component: HomeView },
  { path: '/scan', name: 'scan', component: ScanView },
  { path: '/generate', name: 'generate', component: GenerateBillView },
  { path: '/invoices/verify/:token', name: 'verify-invoice', component: SharedInvoiceView, props: true },
  { path: '/bills/:id/review', name: 'review', component: ReviewView, props: true },
  { path: '/bills/:id/analysis', name: 'analysis', component: AnalysisView, props: true },
  { path: '/prices', name: 'prices', component: PricesView },
  { path: '/history', name: 'history', component: HistoryView },
  { path: '/ask', name: 'ask', component: AskAiView },
  { path: '/profile', name: 'profile', component: ProfileView },
]

export default createRouter({
  history: createWebHashHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})
