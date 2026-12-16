/* SPDX-License-Identifier: MIT
 *
 * Android Turnip upload replay. Run once per driver, in a separate process.
 * Timing covers resets and recording. Submission and waiting are separate.
 * Output is CSV. Verify every uploaded byte before the next recording.
 */
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>
#include <hardware/hwvulkan.h>
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <inttypes.h>

#define CHECK(call) do { \
   VkResult result = (call); \
   if (result != VK_SUCCESS) { \
      fprintf(stderr, "%s returned %d\n", #call, (int)result); \
      return EXIT_FAILURE; \
   } \
} while (0)

#define LOAD(fn, get, parent) \
   PFN_vk##fn fn = (PFN_vk##fn)get(parent, "vk" #fn); \
   if (!fn) { fprintf(stderr, "Missing vk%s\n", #fn); return EXIT_FAILURE; }

enum { CHUNK = 65536, BLOCKS = 101, WORDS = CHUNK / 4, BYTES = CHUNK * BLOCKS };

static uint64_t
now_ns(void)
{
   struct timespec ts;
   clock_gettime(CLOCK_MONOTONIC, &ts);
   return (uint64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}

int
main(int argc, char **argv)
{
   if (argc != 2) {
      fprintf(stderr, "Pass the path to one Android Turnip shared library.\n");
      return EXIT_FAILURE;
   }

   void *lib = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
   if (!lib) {
      fprintf(stderr, "%s\n", dlerror());
      return EXIT_FAILURE;
   }
   hwvulkan_module_t *module = dlsym(lib, HAL_MODULE_INFO_SYM_AS_STR);
   hw_device_t *hal = NULL;
   if (!module || !module->common.methods || !module->common.methods->open ||
       module->common.methods->open(&module->common, HWVULKAN_DEVICE_0, &hal) ||
       !hal)
      return EXIT_FAILURE;
   PFN_vkGetInstanceProcAddr get = ((hwvulkan_device_t *)hal)->GetInstanceProcAddr;
   if (!get)
      return EXIT_FAILURE;

   LOAD(CreateInstance, get, VK_NULL_HANDLE);
   const VkApplicationInfo app = {
      .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
      .pApplicationName = "Duo uploads",
      .apiVersion = VK_API_VERSION_1_3,
   };
   const VkInstanceCreateInfo ci = {
      .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
      .pApplicationInfo = &app,
   };
   VkInstance instance;
   CHECK(CreateInstance(&ci, NULL, &instance));
   LOAD(EnumeratePhysicalDevices, get, instance);
   LOAD(GetPhysicalDeviceMemoryProperties, get, instance);
   LOAD(GetPhysicalDeviceQueueFamilyProperties, get, instance);
   LOAD(CreateDevice, get, instance);
   LOAD(GetDeviceProcAddr, get, instance);
   LOAD(DestroyInstance, get, instance);

   uint32_t count = 1;
   VkPhysicalDevice physical;
   CHECK(EnumeratePhysicalDevices(instance, &count, &physical));
   if (count != 1)
      return EXIT_FAILURE;
   count = 1;
   VkQueueFamilyProperties family;
   GetPhysicalDeviceQueueFamilyProperties(physical, &count, &family);
   if (count != 1 || !family.queueCount || !(family.queueFlags & VK_QUEUE_GRAPHICS_BIT))
      return EXIT_FAILURE;
   const float priority = 1.0f;
   const VkDeviceQueueCreateInfo qi = {
      .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
      .queueCount = 1,
      .pQueuePriorities = &priority,
   };
   const VkDeviceCreateInfo di = {
      .sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
      .queueCreateInfoCount = 1,
      .pQueueCreateInfos = &qi,
   };
   VkDevice dev;
   CHECK(CreateDevice(physical, &di, NULL, &dev));
#define DEVICE(fn) LOAD(fn, GetDeviceProcAddr, dev)
   DEVICE(GetDeviceQueue);
   DEVICE(CreateBuffer);
   DEVICE(GetBufferMemoryRequirements);
   DEVICE(AllocateMemory);
   DEVICE(BindBufferMemory);
   DEVICE(MapMemory);
   DEVICE(CreateCommandPool);
   DEVICE(AllocateCommandBuffers);
   DEVICE(ResetCommandBuffer);
   DEVICE(BeginCommandBuffer);
   DEVICE(CmdUpdateBuffer);
   DEVICE(CmdPipelineBarrier);
   DEVICE(EndCommandBuffer);
   DEVICE(QueueSubmit);
   DEVICE(DeviceWaitIdle);
   DEVICE(DestroyCommandPool);
   DEVICE(UnmapMemory);
   DEVICE(DestroyBuffer);
   DEVICE(FreeMemory);
   DEVICE(DestroyDevice);

   VkQueue queue;
   GetDeviceQueue(dev, 0, 0, &queue);
   const VkBufferCreateInfo bi = {
      .sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
      .size = BYTES,
      .usage = VK_BUFFER_USAGE_TRANSFER_DST_BIT,
   };
   VkBuffer buffer;
   CHECK(CreateBuffer(dev, &bi, NULL, &buffer));
   VkMemoryRequirements req;
   GetBufferMemoryRequirements(dev, buffer, &req);
   VkPhysicalDeviceMemoryProperties properties;
   GetPhysicalDeviceMemoryProperties(physical, &properties);
   VkMemoryPropertyFlags flags = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT |
                                 VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
   uint32_t type;
   for (type = 0; type < properties.memoryTypeCount; ++type) {
      if ((req.memoryTypeBits & (1u << type)) &&
          (properties.memoryTypes[type].propertyFlags & flags) == flags)
         break;
   }
   if (type == properties.memoryTypeCount)
      return EXIT_FAILURE;
   const VkMemoryAllocateInfo ai = {
      .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
      .allocationSize = req.size,
      .memoryTypeIndex = type,
   };
   VkDeviceMemory mem;
   CHECK(AllocateMemory(dev, &ai, NULL, &mem));
   CHECK(BindBufferMemory(dev, buffer, mem, 0));
   void *mapped;
   CHECK(MapMemory(dev, mem, 0, VK_WHOLE_SIZE, 0, &mapped));

   const VkCommandPoolCreateInfo pool_info = {
      .sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
      .flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,
   };
   VkCommandPool pool;
   CHECK(CreateCommandPool(dev, &pool_info, NULL, &pool));
   const VkCommandBufferAllocateInfo alloc_info = {
      .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
      .commandPool = pool,
      .commandBufferCount = 1,
   };
   VkCommandBuffer cmd;
   CHECK(AllocateCommandBuffers(dev, &alloc_info, &cmd));
   const VkCommandBufferBeginInfo begin = {
      .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
   };
   const VkMemoryBarrier barrier = {
      .sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
      .srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT,
      .dstAccessMask = VK_ACCESS_HOST_READ_BIT,
   };
   const VkSubmitInfo submit = {
      .sType = VK_STRUCTURE_TYPE_SUBMIT_INFO,
      .commandBufferCount = 1,
      .pCommandBuffers = &cmd,
   };

   uint32_t *source = malloc(BYTES);
   if (!source)
      return EXIT_FAILURE;
   for (unsigned i = 0; i < BYTES / 4; ++i)
      source[i] = 0x91324305u * i ^ ((i + 356) * 21887u);

   uint64_t checked = 0;
   puts("iteration,release,blocks,record_ns,submit_and_wait_ns");
   for (unsigned i = 0; i < 33; ++i) {
      const unsigned blocks = (i == 6 || i == 21) ? 1 : BLOCKS;
      const VkCommandBufferResetFlags release = (i == 12 || i == 26) ?
         VK_COMMAND_BUFFER_RESET_RELEASE_RESOURCES_BIT : 0;
      for (unsigned j = 0; j < blocks; ++j) {
         source[j * WORDS + (i * 239 + j) % WORDS] ^= 0x5ab54617u * (i + 1);
         source[j * WORDS] = j | (i << 8);
         source[(j + 1) * WORDS - 1] = ~(j | (i << 8));
      }

      uint64_t t0 = now_ns();
      if (i)
         CHECK(ResetCommandBuffer(cmd, release));
      CHECK(BeginCommandBuffer(cmd, &begin));
      for (unsigned j = 0; j < blocks; ++j)
         CmdUpdateBuffer(cmd, buffer, j * CHUNK, CHUNK, source + j * WORDS);
      CmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT,
                         VK_PIPELINE_STAGE_HOST_BIT, 0,
                         1, &barrier, 0, NULL, 0, NULL);
      CHECK(EndCommandBuffer(cmd));
      uint64_t t1 = now_ns();
      CHECK(QueueSubmit(queue, 1, &submit, VK_NULL_HANDLE));
      CHECK(DeviceWaitIdle(dev));
      uint64_t t2 = now_ns();

      if (memcmp(source, mapped, blocks * CHUNK) != 0) {
         fprintf(stderr, "Readback failed in iteration %u\n", i);
         return EXIT_FAILURE;
      }
      checked += blocks * CHUNK;
      printf("%u,%u,%u,%" PRIu64 ",%" PRIu64 "\n",
             i, release, blocks, t1 - t0, t2 - t1);
   }

   free(source);
   DestroyCommandPool(dev, pool, NULL);
   UnmapMemory(dev, mem);
   DestroyBuffer(dev, buffer, NULL);
   FreeMemory(dev, mem, NULL);
   DestroyDevice(dev, NULL);
   DestroyInstance(instance, NULL);
   if (hal->close)
      hal->close(hal);
   fprintf(stderr, "Verified %" PRIu64 " bytes\n", checked);
   return EXIT_SUCCESS;
}
