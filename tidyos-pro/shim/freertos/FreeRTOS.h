// FreeRTOS on top of Linux threads (what FabGL and TidyOS use of it).
#pragma once
#include "../esp_all.h"
#include <limits.h>
typedef int BaseType_t; typedef unsigned UBaseType_t; typedef uint32_t TickType_t; typedef uint32_t StackType_t;
#define pdTRUE 1
#define pdFALSE 0
#define pdPASS 1
#define pdFAIL 0
#define errQUEUE_FULL 0
#define portMAX_DELAY 0xffffffffu
#define portTICK_PERIOD_MS 1
#define configTICK_RATE_HZ 1000
#define pdMS_TO_TICKS(x) ((TickType_t)(x))
#define portNUM_PROCESSORS 2
#define tskNO_AFFINITY 0x7fffffff
#define tskIDLE_PRIORITY 0
#define configMAX_PRIORITIES 25
typedef struct ShimTask * TaskHandle_t;
typedef void (*TaskFunction_t)(void *);
#ifdef __cplusplus
extern "C" {
#endif
BaseType_t xTaskCreatePinnedToCore(TaskFunction_t, const char *, uint32_t, void *, UBaseType_t, TaskHandle_t *, BaseType_t);
static inline BaseType_t xTaskCreate(TaskFunction_t f, const char * n, uint32_t s, void * a, UBaseType_t p, TaskHandle_t * h) { return xTaskCreatePinnedToCore(f, n, s, a, p, h, 0); }
void vTaskDelete(TaskHandle_t);
void vTaskDelay(TickType_t);
void vTaskDelayUntil(TickType_t *, TickType_t);
TickType_t xTaskGetTickCount(void);
TaskHandle_t xTaskGetCurrentTaskHandle(void);
void vTaskSuspend(TaskHandle_t); void vTaskResume(TaskHandle_t);
void vTaskSuspendAll(void); BaseType_t xTaskResumeAll(void);
int xTaskGetSchedulerState(void);
BaseType_t xTaskGetAffinity(TaskHandle_t);
char * pcTaskGetName(TaskHandle_t);
UBaseType_t uxTaskGetStackHighWaterMark(TaskHandle_t);
UBaseType_t uxTaskGetNumberOfTasks(void);
void vTaskPrioritySet(TaskHandle_t, UBaseType_t); UBaseType_t uxTaskPriorityGet(TaskHandle_t);
uint32_t ulTaskNotifyTake(BaseType_t, TickType_t); BaseType_t xTaskNotifyGive(TaskHandle_t); void vTaskNotifyGiveFromISR(TaskHandle_t, BaseType_t *);
typedef enum { eNoAction, eSetBits, eIncrement, eSetValueWithOverwrite, eSetValueWithoutOverwrite } eNotifyAction;
BaseType_t xTaskNotify(TaskHandle_t, uint32_t, eNotifyAction);
static inline int xPortGetCoreID(void) { return 0; }
static inline bool xPortInIsrContext(void) { return false; }
#define taskSCHEDULER_RUNNING 2
#define taskSCHEDULER_SUSPENDED 0
#define taskSCHEDULER_NOT_STARTED 1
typedef enum { eRunning, eReady, eBlocked, eSuspended, eDeleted, eInvalid } eTaskState;
typedef struct { TaskHandle_t xHandle; const char * pcTaskName; UBaseType_t xTaskNumber; eTaskState eCurrentState; UBaseType_t uxCurrentPriority, uxBasePriority; uint32_t ulRunTimeCounter; StackType_t * pxStackBase; uint32_t usStackHighWaterMark; BaseType_t xCoreID; } TaskStatus_t;
UBaseType_t uxTaskGetSystemState(TaskStatus_t *, UBaseType_t, uint32_t *);
typedef struct { void * pxTCB; void * pxTopOfStack, * pxEndOfStack; } TaskSnapshot_t; UBaseType_t uxTaskGetSnapshotAll(TaskSnapshot_t *, UBaseType_t, UBaseType_t *); static inline eTaskState eTaskGetState(TaskHandle_t t) { (void)t; return eBlocked; }
// queues and semaphores
typedef struct ShimQueue * QueueHandle_t; typedef QueueHandle_t SemaphoreHandle_t;
QueueHandle_t xQueueCreate(UBaseType_t, UBaseType_t);
void vQueueDelete(QueueHandle_t);
BaseType_t xQueueGenericSend(QueueHandle_t, const void *, TickType_t, int where);
BaseType_t xQueueReceive(QueueHandle_t, void *, TickType_t);
BaseType_t xQueuePeek(QueueHandle_t, void *, TickType_t);
UBaseType_t uxQueueMessagesWaiting(QueueHandle_t);
BaseType_t xQueueReset(QueueHandle_t);
#define queueSEND_TO_BACK 0
#define queueSEND_TO_FRONT 1
#define xQueueSend(q, p, t) xQueueGenericSend(q, p, t, 0)
#define xQueueSendToBack(q, p, t) xQueueGenericSend(q, p, t, 0)
#define xQueueSendToFront(q, p, t) xQueueGenericSend(q, p, t, 1)
#define xQueueOverwrite(q, p) xQueueGenericSend(q, p, 0, 2)
#define xQueueSendFromISR(q, p, w) xQueueGenericSend(q, p, 0, 0)
#define xQueueSendToBackFromISR(q, p, w) xQueueGenericSend(q, p, 0, 0)
#define xQueueSendToFrontFromISR(q, p, w) xQueueGenericSend(q, p, 0, 1)
#define xQueueOverwriteFromISR(q, p, w) xQueueGenericSend(q, p, 0, 2)
#define xQueueReceiveFromISR(q, p, w) xQueueReceive(q, p, 0)
#define xQueuePeekFromISR(q, p) xQueuePeek(q, p, 0)
#define uxQueueMessagesWaitingFromISR uxQueueMessagesWaiting
#define xQueueIsQueueFullFromISR(q) 0
SemaphoreHandle_t xSemaphoreCreateMutex(void); SemaphoreHandle_t xSemaphoreCreateRecursiveMutex(void); SemaphoreHandle_t xSemaphoreCreateBinary(void); SemaphoreHandle_t xSemaphoreCreateCounting(UBaseType_t, UBaseType_t);
BaseType_t xSemaphoreTake(SemaphoreHandle_t, TickType_t); BaseType_t xSemaphoreGive(SemaphoreHandle_t);
#define xSemaphoreTakeRecursive xSemaphoreTake
#define xSemaphoreGiveRecursive xSemaphoreGive
#define xSemaphoreGiveFromISR(s, w) xSemaphoreGive(s)
#define xSemaphoreTakeFromISR(s, w) xSemaphoreTake(s, 0)
#define vSemaphoreDelete vQueueDelete
// timers
typedef struct ShimTimer * TimerHandle_t; typedef void (*TimerCallbackFunction_t)(TimerHandle_t);
TimerHandle_t xTimerCreate(const char *, TickType_t, UBaseType_t, void *, TimerCallbackFunction_t);
BaseType_t xTimerStart(TimerHandle_t, TickType_t); BaseType_t xTimerStop(TimerHandle_t, TickType_t); BaseType_t xTimerDelete(TimerHandle_t, TickType_t); BaseType_t xTimerReset(TimerHandle_t, TickType_t);
BaseType_t xTimerChangePeriod(TimerHandle_t, TickType_t, TickType_t); BaseType_t xTimerIsTimerActive(TimerHandle_t);
void * pvTimerGetTimerID(TimerHandle_t); void vTimerSetTimerID(TimerHandle_t, void *);
// stream buffers
typedef struct ShimStream * StreamBufferHandle_t;
StreamBufferHandle_t xStreamBufferCreate(size_t, size_t); void vStreamBufferDelete(StreamBufferHandle_t);
size_t xStreamBufferSend(StreamBufferHandle_t, const void *, size_t, TickType_t); size_t xStreamBufferReceive(StreamBufferHandle_t, void *, size_t, TickType_t);
BaseType_t xStreamBufferReset(StreamBufferHandle_t); BaseType_t xStreamBufferIsEmpty(StreamBufferHandle_t); size_t xStreamBufferBytesAvailable(StreamBufferHandle_t); size_t xStreamBufferSpacesAvailable(StreamBufferHandle_t);
// "interrupts off" = one big lock
typedef struct { int x; } portMUX_TYPE;
#define portMUX_INITIALIZER_UNLOCKED { 0 }
#define portMUX_INITIALIZE(m) (void)(m)
void shimLock(void); void shimUnlock(void);
#define portENTER_CRITICAL(m) shimLock()
#define portEXIT_CRITICAL(m) shimUnlock()
#define portENTER_CRITICAL_ISR(m) shimLock()
#define portEXIT_CRITICAL_ISR(m) shimUnlock()
#define portENTER_CRITICAL_SAFE(m) shimLock()
#define portEXIT_CRITICAL_SAFE(m) shimUnlock()
#define taskENTER_CRITICAL(m) shimLock()
#define taskEXIT_CRITICAL(m) shimUnlock()
#define portYIELD_FROM_ISR(...) (void)0
#define taskYIELD() vTaskDelay(0)
#define portYIELD() vTaskDelay(0)
#ifdef __cplusplus
}
#endif
