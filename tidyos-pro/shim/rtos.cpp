#include "freertos/FreeRTOS.h"
#include <chrono>
#include <condition_variable>
#include <deque>
#include <list>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
#include <pthread.h>
#include <time.h>
#include <unistd.h>
#include <errno.h>
using namespace std::chrono;
typedef std::unique_lock<std::mutex> UL;
template <class P> static bool waitFor(std::condition_variable & cv, UL & l, TickType_t t, P ok)
{
  if (ok()) return true;
  if (t == 0) return false;
  if (t == portMAX_DELAY) { cv.wait(l, ok); return true; }
  return cv.wait_for(l, milliseconds(t), ok);
}

// ---- tasks
struct ShimTask { std::string name; TaskFunction_t fn = nullptr; void * arg = nullptr; pthread_t th; unsigned prio = 1; int core = 0; clockid_t clk = 0; uint32_t note = 0; std::mutex m; std::condition_variable cv; bool paused = false; };
static std::mutex s_tm; static std::list<ShimTask *> s_tasks; static thread_local ShimTask * t_me = nullptr;
struct TaskEnd {};
static void * runTask(void * p)
{
  ShimTask * t = t_me = (ShimTask *)p;
  pthread_setname_np(pthread_self(), t->name.substr(0, 15).c_str());
  pthread_getcpuclockid(pthread_self(), &t->clk);
  { UL l(s_tm); s_tasks.push_back(t); }
  try { t->fn(t->arg); } catch (TaskEnd &) {}
  { UL l(s_tm); s_tasks.remove(t); }                 // (its few bytes stay: something may still hold the handle)
  return nullptr;
}
static ShimTask * me() { if (!t_me) { t_me = new ShimTask; t_me->name = "main"; t_me->th = pthread_self(); pthread_getcpuclockid(t_me->th, &t_me->clk); UL l(s_tm); s_tasks.push_back(t_me); } return t_me; }
extern "C" {
BaseType_t xTaskCreatePinnedToCore(TaskFunction_t f, const char * n, uint32_t, void * a, UBaseType_t p, TaskHandle_t * h, BaseType_t core)
{
  ShimTask * t = new ShimTask; t->fn = f; t->arg = a; t->name = n ? n : "task"; t->prio = p; t->core = core == 1 ? 1 : 0;
  if (h) *h = t;
  pthread_attr_t at; pthread_attr_init(&at); pthread_attr_setstacksize(&at, 2 << 20); pthread_attr_setdetachstate(&at, PTHREAD_CREATE_DETACHED);
  int r = pthread_create(&t->th, &at, runTask, t); pthread_attr_destroy(&at);
  return r ? pdFAIL : pdPASS;
}
void vTaskDelete(TaskHandle_t t) { if (!t || t == t_me) throw TaskEnd(); /* another task: Linux can't safely kill it; park it */ vTaskSuspend(t); }
static void checkPause() { ShimTask * t = me(); if (t->paused) { UL l(t->m); t->cv.wait(l, [t] { return !t->paused; }); } }
void vTaskDelay(TickType_t t) { checkPause(); if (t) std::this_thread::sleep_for(milliseconds(t)); else std::this_thread::yield(); checkPause(); }
void vTaskDelayUntil(TickType_t * last, TickType_t inc) { *last += inc; int32_t d = (int32_t)(*last - xTaskGetTickCount()); if (d > 0) vTaskDelay(d); }
TickType_t xTaskGetTickCount(void) { return (TickType_t)(esp_timer_get_time() / 1000); }
TaskHandle_t xTaskGetCurrentTaskHandle(void) { return me(); }
void vTaskSuspend(TaskHandle_t t) { ShimTask * k = t ? t : me(); { UL l(k->m); k->paused = true; } if (k == t_me) checkPause(); }
void vTaskResume(TaskHandle_t t) { if (!t) return; { UL l(t->m); t->paused = false; } t->cv.notify_all(); }
void vTaskSuspendAll(void) { shimLock(); } BaseType_t xTaskResumeAll(void) { shimUnlock(); return pdTRUE; }
int xTaskGetSchedulerState(void) { return taskSCHEDULER_RUNNING; }
BaseType_t xTaskGetAffinity(TaskHandle_t t) { return t ? t->core : 0; }
char * pcTaskGetName(TaskHandle_t t) { return (char *)(t ? t : me())->name.c_str(); }
UBaseType_t uxTaskGetStackHighWaterMark(TaskHandle_t) { return 100000; }
UBaseType_t uxTaskGetNumberOfTasks(void) { UL l(s_tm); return s_tasks.size(); }
void vTaskPrioritySet(TaskHandle_t t, UBaseType_t p) { (t ? t : me())->prio = p; } UBaseType_t uxTaskPriorityGet(TaskHandle_t t) { return (t ? t : me())->prio; }
UBaseType_t uxTaskGetSystemState(TaskStatus_t * a, UBaseType_t n, uint32_t * total)
{
  UL l(s_tm); UBaseType_t k = 0;
  for (ShimTask * t : s_tasks) { if (k >= n) break; timespec ts = {}; clock_gettime(t->clk, &ts);
    a[k] = {}; a[k].xHandle = t; a[k].pcTaskName = t->name.c_str(); a[k].xTaskNumber = k; a[k].eCurrentState = eBlocked; a[k].uxCurrentPriority = a[k].uxBasePriority = t->prio; a[k].ulRunTimeCounter = ts.tv_sec * 1000000u + ts.tv_nsec / 1000; a[k].usStackHighWaterMark = 100000; a[k].xCoreID = t->core; ++k; }
  if (total) *total = (uint32_t)esp_timer_get_time();
  return k;
}
UBaseType_t uxTaskGetSnapshotAll(TaskSnapshot_t * a, UBaseType_t n, UBaseType_t * z) { UL l(s_tm); UBaseType_t k = 0; for (ShimTask * t : s_tasks) if (k < n) { a[k] = {}; a[k++].pxTCB = t; } if (z) *z = 0; return k; }
BaseType_t xTaskNotify(TaskHandle_t t, uint32_t v, eNotifyAction a) { { UL l(t->m); if (a == eSetBits) t->note |= v; else if (a == eIncrement) ++t->note; else t->note = v; } t->cv.notify_all(); return pdPASS; }
BaseType_t xTaskNotifyGive(TaskHandle_t t) { return xTaskNotify(t, 0, eIncrement); }
void vTaskNotifyGiveFromISR(TaskHandle_t t, BaseType_t *) { xTaskNotifyGive(t); }
uint32_t ulTaskNotifyTake(BaseType_t clear, TickType_t w) { ShimTask * t = me(); UL l(t->m); if (!waitFor(t->cv, l, w, [t] { return t->note > 0; })) return 0; uint32_t v = t->note; t->note = clear ? 0 : v - 1; return v; }
static std::recursive_mutex s_big; void shimLock(void) { s_big.lock(); } void shimUnlock(void) { s_big.unlock(); }

// ---- queues and semaphores
}
struct ShimQueue { std::mutex m; std::condition_variable rd, wr; size_t cap, size; std::deque<std::vector<uint8_t>> q; int kind = 0; unsigned count = 0, max = 1; pthread_t owner; unsigned depth = 0; };
extern "C" {
QueueHandle_t xQueueCreate(UBaseType_t n, UBaseType_t s) { ShimQueue * q = new ShimQueue; q->cap = n; q->size = s; return q; }
void vQueueDelete(QueueHandle_t q) { delete q; }
BaseType_t xQueueGenericSend(QueueHandle_t q, const void * p, TickType_t w, int where)
{
  { UL l(q->m); if (where == 2) q->q.clear(); if (!waitFor(q->wr, l, w, [q] { return q->q.size() < q->cap; })) return errQUEUE_FULL;
    std::vector<uint8_t> v((const uint8_t *)p, (const uint8_t *)p + q->size); if (where == 1) q->q.push_front(std::move(v)); else q->q.push_back(std::move(v)); }
  q->rd.notify_one(); return pdTRUE;
}
BaseType_t xQueueReceive(QueueHandle_t q, void * p, TickType_t w) { { UL l(q->m); if (!waitFor(q->rd, l, w, [q] { return !q->q.empty(); })) return pdFALSE; memcpy(p, q->q.front().data(), q->size); q->q.pop_front(); } q->wr.notify_one(); return pdTRUE; }
BaseType_t xQueuePeek(QueueHandle_t q, void * p, TickType_t w) { { UL l(q->m); if (!waitFor(q->rd, l, w, [q] { return !q->q.empty(); })) return pdFALSE; memcpy(p, q->q.front().data(), q->size); } q->rd.notify_one(); return pdTRUE; }
UBaseType_t uxQueueMessagesWaiting(QueueHandle_t q) { UL l(q->m); return q->q.size(); }
BaseType_t xQueueReset(QueueHandle_t q) { { UL l(q->m); q->q.clear(); } q->wr.notify_all(); return pdPASS; }
static SemaphoreHandle_t sem(int kind, unsigned c, unsigned m) { ShimQueue * q = new ShimQueue; q->kind = kind; q->count = c; q->max = m; return q; }
SemaphoreHandle_t xSemaphoreCreateMutex(void) { return sem(1, 1, 1); } SemaphoreHandle_t xSemaphoreCreateRecursiveMutex(void) { return sem(2, 1, 1); }
SemaphoreHandle_t xSemaphoreCreateBinary(void) { return sem(1, 0, 1); } SemaphoreHandle_t xSemaphoreCreateCounting(UBaseType_t m, UBaseType_t c) { return sem(1, c, m); }
BaseType_t xSemaphoreTake(SemaphoreHandle_t q, TickType_t w)
{
  UL l(q->m); if (q->kind == 2 && q->depth && pthread_equal(q->owner, pthread_self())) { ++q->depth; return pdTRUE; }
  if (!waitFor(q->rd, l, w, [q] { return q->count > 0; })) return pdFALSE;
  --q->count; if (q->kind == 2) { q->owner = pthread_self(); q->depth = 1; } return pdTRUE;
}
BaseType_t xSemaphoreGive(SemaphoreHandle_t q) { { UL l(q->m); if (q->kind == 2 && q->depth > 1) { --q->depth; return pdTRUE; } q->depth = 0; if (q->count >= q->max) return pdFALSE; ++q->count; } q->rd.notify_one(); return pdTRUE; }
}
// ---- timers: one thread runs them all
struct ShimTimer { TickType_t period; bool again, on = false, dead = false; void * id; TimerCallbackFunction_t cb; int64_t due = 0; };
static std::mutex s_wm; static std::condition_variable s_wcv; static std::list<ShimTimer *> s_timers;
static int64_t nowMs() { return esp_timer_get_time() / 1000; }
static void timerLoop()
{
  UL l(s_wm);
  for (;;) {
    int64_t now = nowMs(), next = now + 1000; ShimTimer * run = nullptr;
    for (auto i = s_timers.begin(); i != s_timers.end();) { ShimTimer * t = *i; if (t->dead) { i = s_timers.erase(i); delete t; continue; } if (t->on) { if (t->due <= now) { run = t; break; } next = std::min(next, t->due); } ++i; }
    if (run) { if (run->again) run->due = std::max(run->due + (int64_t)run->period, now + 1); else run->on = false; l.unlock(); run->cb(run); l.lock(); continue; }
    s_wcv.wait_for(l, milliseconds(std::max<int64_t>(1, next - now)));
  }
}
extern "C" {
TimerHandle_t xTimerCreate(const char *, TickType_t p, UBaseType_t again, void * id, TimerCallbackFunction_t cb)
{
  static bool started = false; ShimTimer * t = new ShimTimer{ p ? p : 1, again != 0 }; t->id = id; t->cb = cb;
  UL l(s_wm); s_timers.push_back(t); if (!started) { started = true; std::thread(timerLoop).detach(); } return t;
}
BaseType_t xTimerStart(TimerHandle_t t, TickType_t) { { UL l(s_wm); t->on = true; t->due = nowMs() + t->period; } s_wcv.notify_one(); return pdPASS; }
BaseType_t xTimerReset(TimerHandle_t t, TickType_t w) { return xTimerStart(t, w); }
BaseType_t xTimerStop(TimerHandle_t t, TickType_t) { UL l(s_wm); t->on = false; return pdPASS; }
BaseType_t xTimerDelete(TimerHandle_t t, TickType_t) { { UL l(s_wm); t->on = false; t->dead = true; } s_wcv.notify_one(); return pdPASS; }
BaseType_t xTimerChangePeriod(TimerHandle_t t, TickType_t p, TickType_t w) { { UL l(s_wm); t->period = p ? p : 1; } return xTimerStart(t, w); }
BaseType_t xTimerIsTimerActive(TimerHandle_t t) { UL l(s_wm); return t->on; }
void * pvTimerGetTimerID(TimerHandle_t t) { return t->id; } void vTimerSetTimerID(TimerHandle_t t, void * id) { t->id = id; }
}
// ---- stream buffers
struct ShimStream { std::mutex m; std::condition_variable rd, wr; std::deque<uint8_t> q; size_t cap; };
extern "C" {
StreamBufferHandle_t xStreamBufferCreate(size_t n, size_t) { ShimStream * s = new ShimStream; s->cap = n; return s; } void vStreamBufferDelete(StreamBufferHandle_t s) { delete s; }
size_t xStreamBufferSend(StreamBufferHandle_t s, const void * p, size_t n, TickType_t w) { size_t k; { UL l(s->m); waitFor(s->wr, l, w, [s] { return s->q.size() < s->cap; }); k = std::min(n, s->cap - s->q.size()); s->q.insert(s->q.end(), (const uint8_t *)p, (const uint8_t *)p + k); } s->rd.notify_one(); return k; }
size_t xStreamBufferReceive(StreamBufferHandle_t s, void * p, size_t n, TickType_t w) { size_t k; { UL l(s->m); waitFor(s->rd, l, w, [s] { return !s->q.empty(); }); k = std::min(n, s->q.size()); std::copy_n(s->q.begin(), k, (uint8_t *)p); s->q.erase(s->q.begin(), s->q.begin() + k); } s->wr.notify_one(); return k; }
BaseType_t xStreamBufferReset(StreamBufferHandle_t s) { { UL l(s->m); s->q.clear(); } s->wr.notify_all(); return pdPASS; } BaseType_t xStreamBufferIsEmpty(StreamBufferHandle_t s) { UL l(s->m); return s->q.empty(); }
size_t xStreamBufferBytesAvailable(StreamBufferHandle_t s) { UL l(s->m); return s->q.size(); } size_t xStreamBufferSpacesAvailable(StreamBufferHandle_t s) { UL l(s->m); return s->cap - s->q.size(); }
}
