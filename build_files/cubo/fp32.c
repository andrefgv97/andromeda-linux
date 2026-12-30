/* Andromeda Linux · rendimiento aritmético FP32 de la Radeon 780M.
 * Solo se ejecuta con --json. La autoprueba nunca envía trabajo al dispositivo.
 * SPDX-FileCopyrightText: 2026 Andromeda Linux
 * SPDX-License-Identifier: GPL-2.0-or-later
 */
#define _GNU_SOURCE
#include <vulkan/vulkan.h>
#include <ctype.h>
#include <inttypes.h>
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef FP32_SPV
#define FP32_SPV "/usr/share/andromeda/fp32.spv"
#endif

enum { LOCAL = 128, CANALES = 16, PASOS = 8, MEDIDAS = 15, CALENTAMIENTO = 7 };
#ifdef FP32_VALIDAR_MESA
/* Binario independiente de CI. Ejecuta una carga diminuta para validar el
 * circuito Vulkan, no produce métricas y nunca se instala en el sistema. */
enum { GRUPOS = 4, VUELTAS = 4096 };
#else
enum { GRUPOS = 1024, VUELTAS = 4096 };
#endif
enum { HILOS = LOCAL * GRUPOS };
static const uint64_t operaciones = (uint64_t)HILOS * VUELTAS * PASOS * CANALES * 2;
typedef struct { uint32_t vueltas, semilla; float factor, suma; } Parametros;
_Static_assert(sizeof(Parametros) == 16, "push constants");
static const Parametros parametros = {VUELTAS, 0, 0x1.00001p0f, 0x1p-22f};

static bool es_255(const char *cpu) {
    const char *modelo = strcasestr(cpu, "AMD Ryzen 7 ");
    if (!modelo) return false;
    modelo += strlen("AMD Ryzen 7 ");
    if (toupper((unsigned char)*modelo) == 'H') modelo++;
    else if (!strcasestr(modelo, "Radeon 780M")) return false;
    while (*modelo == ' ') modelo++;
    return !strncmp(modelo, "255", 3) && !isalnum((unsigned char)modelo[3]);
}

/* El ID Phoenix 15bf se comparte con la 740M y 760M. Solo aceptar un nombre
 * genérico si coincide también el procesador y el dispositivo es integrado. */
static const char *identificar(const VkPhysicalDeviceProperties *p, const char *cpu) {
    const char *n = p->deviceName;
    if (p->vendorID != 0x1002 || p->deviceType != VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU ||
        !strcasestr(n, "Radeon") || strcasestr(n, "llvmpipe") || strcasestr(n, "lavapipe") ||
        strcasestr(n, "swiftshader") || strcasestr(n, "virtio")) return NULL;
    const char *m = strcasestr(n, "780M");
    if (m && m > n && !isalnum((unsigned char)m[-1]) && !isalnum((unsigned char)m[4]))
        return "nombre";
    if (p->deviceID != 0x15bf || !es_255(cpu)) return NULL;
    const char *genericos[] = {"AMD Radeon Graphics", "AMD Radeon(TM) Graphics", "AMD Radeon Graphics (RADV PHOENIX)",
                               "AMD Radeon(TM) Graphics (RADV PHOENIX)", "AMD Radeon Graphics (RADV GFX1103_R1)"};
    for (size_t i = 0; i < sizeof genericos / sizeof *genericos; i++)
        if (!strcasecmp(n, genericos[i])) return "pci_cpu";
    return NULL;
}

static void procesador(char t[512]) {
    FILE *f = fopen("/proc/cpuinfo", "r");
    t[0] = 0;
    if (!f) return;
    while (fgets(t, 512, f)) {
        if (!strncmp(t, "model name", 10)) break;
        t[0] = 0;
    }
    fclose(f);
}

/* El monitor identifica su tarjeta por dominio, bus, dispositivo y función de
 * sysfs. Verificar los cuatro campos en Vulkan antes de crear el dispositivo
 * lógico. DRI_PRIME solo cambia la selección preferida del controlador. */
static bool formato_pci(char direccion[16], const VkPhysicalDevicePCIBusInfoPropertiesEXT *b) {
    if (b->pciDomain > 0xffff || b->pciBus > 0xff || b->pciDevice > 31 || b->pciFunction > 7)
        return false;
    return snprintf(direccion, 16, "%04x:%02x:%02x.%x", b->pciDomain, b->pciBus, b->pciDevice, b->pciFunction) == 12;
}

static bool pci_de(VkPhysicalDevice fisico, char direccion[16]) {
    uint32_t n = 0;
    if (vkEnumerateDeviceExtensionProperties(fisico, NULL, &n, NULL) != VK_SUCCESS || !n) return false;
    VkExtensionProperties *ext = calloc(n, sizeof *ext);
    if (!ext) return false;
    bool admite = false;
    if (vkEnumerateDeviceExtensionProperties(fisico, NULL, &n, ext) == VK_SUCCESS) {
        for (uint32_t i = 0; i < n; i++)
            if (!strcmp(ext[i].extensionName, VK_EXT_PCI_BUS_INFO_EXTENSION_NAME)) admite = true;
    }
    free(ext);
    if (!admite) return false;
    VkPhysicalDevicePCIBusInfoPropertiesEXT b = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PCI_BUS_INFO_PROPERTIES_EXT,
        .pciDomain = UINT32_MAX, .pciBus = UINT32_MAX, .pciDevice = UINT32_MAX, .pciFunction = UINT32_MAX};
    VkPhysicalDeviceProperties2 p = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, .pNext = &b};
    vkGetPhysicalDeviceProperties2(fisico, &p);
    return formato_pci(direccion, &b);
}

static double tiempo_ms(uint64_t antes, uint64_t despues, uint32_t bits, double periodo_ns) {
    if (bits < 36 || bits > 64 || !isfinite(periodo_ns) || periodo_ns <= 0) return 0;
    uint64_t ticks = (despues - antes) & (UINT64_MAX >> (64 - bits));
    return (double)ticks * periodo_ns * 1e-6;
}

static double mediana(const double serie[MEDIDAS]) {
    double copia[MEDIDAS];
    for (int i = 0; i < MEDIDAS; i++) {
        int k = i;
        while (k && copia[k - 1] > serie[i]) {
            copia[k] = copia[k - 1];
            k--;
        }
        copia[k] = serie[i];
    }
    return copia[MEDIDAS / 2];
}

/* Usa 256 semillas representables de forma exacta. Los acumuladores permanecen
 * en [0.25, 0.5), y la suma es un múltiplo par de la unidad del último bit.
 * La verificación compara cada canal con la misma recurrencia en CPU. */
static void referencia(float tabla[256]) {
    for (int i = 0; i < 256; i++) {
        float x = 0.25f + (float)i / 2048.0f;
        for (int j = 0; j < PASOS * VUELTAS; j++) x = fmaf(x, parametros.factor, parametros.suma);
        tabla[i] = x;
    }
}

static bool correcto(const float *datos, const float tabla[256], unsigned semilla, unsigned hilos) {
    for (unsigned i = 0; i < hilos; i++)
        for (unsigned c = 0; c < CANALES; c++)
            if (datos[CANALES * i + c] != tabla[(i + c + semilla) & 255]) return false;
    return true;
}

static bool autoprueba(void) {
    VkPhysicalDeviceProperties p = {.vendorID = 0x1002, .deviceID = 0x15bf,
        .deviceType = VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU, .deviceName = "AMD Radeon 780M Graphics (RADV PHOENIX)"};
    const char *cpu = "AMD Ryzen 7 H 255 w/ Radeon 780M Graphics";
    if (!identificar(&p, "") || !es_255("AMD Ryzen 7 H255") || es_255("AMD Ryzen 7 2550X")) return false;
    strcpy(p.deviceName, "AMD Radeon 760M");
    if (identificar(&p, cpu)) return false;
    strcpy(p.deviceName, "AMD Radeon Graphics (RADV PHOENIX)");
    if (!identificar(&p, cpu) || identificar(&p, "AMD Ryzen 5 7640U")) return false;
    p.deviceID = 1;
    if (identificar(&p, cpu)) return false;
    strcpy(p.deviceName, "llvmpipe (AMD Radeon 780M)");
    if (identificar(&p, cpu)) return false;
    strcpy(p.deviceName, "AMD Radeon 780M");
    p.deviceType = VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU;
    if (identificar(&p, cpu)) return false;
    char pci[16];
    VkPhysicalDevicePCIBusInfoPropertiesEXT b = {.pciDomain = 0, .pciBus = 0xc3, .pciDevice = 0x1a, .pciFunction = 1};
    if (!formato_pci(pci, &b) || strcmp(pci, "0000:c3:1a.1")) return false;
    b.pciFunction = 8;
    if (formato_pci(pci, &b)) return false;
    double serie[MEDIDAS];
    for (int i = 0; i < MEDIDAS; i++) serie[i] = MEDIDAS - i;
    if (mediana(serie) != 8 || fabs(tiempo_ms((1ull << 36) - 8, 8, 36, 125) - 0.002) > 1e-10 ||
        tiempo_ms(20, 40, 0, 1) || tiempo_ms(20, 40, 65, 1) ||
        tiempo_ms(0, 1000000, 64, 1) != 1) return false;
    float tabla[256], ejemplo[CANALES];
    referencia(tabla);
    memcpy(ejemplo, tabla, sizeof ejemplo);
    if (!correcto(ejemplo, tabla, 0, 1) || correcto(ejemplo, tabla, 1, 1)) return false;
    ejemplo[15] = NAN;
    return !correcto(ejemplo, tabla, 0, 1);
}

static size_t leer_shader(uint32_t *codigo, size_t capacidad) {
    FILE *f = fopen(FP32_SPV, "rb");
    if (!f) return 0;
    size_t bytes = fread(codigo, 1, capacidad, f);
    bool bien = feof(f) && !ferror(f) && bytes >= 20 && !(bytes % 4) && codigo[0] == 0x07230203;
    fclose(f);
    return bien ? bytes : 0;
}

#ifndef FP32_VALIDAR_MESA
static void nombre_json(const char *s) {
    putchar('"');
    for (; *s; s++) {
        if (*s == '"' || *s == '\\') putchar('\\');
        putchar((unsigned char)*s < 32 ? ' ' : (unsigned char)*s);
    }
    putchar('"');
}

static void imprimir(VkPhysicalDeviceProperties p, const char *seleccion, const char *pci, const double tiempos[MEDIDAS]) {
    double centro = mediana(tiempos), gflops = (double)operaciones / (1e6 * centro);
    printf("{\"ok\":true,\"verificado\":true,\"gpu\":");
    nombre_json(p.deviceName);
    printf(",\"pci_bus\":\"%s\",\"version_prueba\":1", pci);
    printf(",\"pci_id\":\"%04x:%04x\",\"seleccion\":\"%s\",\"controlador\":%u,"
           "\"calentamiento\":%d,\"operaciones\":%" PRIu64 ",\"mediana_ms\":%.6f,\"gflops\":%.3f,\"tflops\":%.6f,"
           "\"muestras_ms\":[", p.vendorID, p.deviceID, seleccion, p.driverVersion, CALENTAMIENTO, operaciones,
           centro, gflops, gflops / 1000);
    for (int i = 0; i < MEDIDAS; i++) printf("%s%.6f", i ? "," : "", tiempos[i]);
    printf("],\"muestras_gflops\":[");
    for (int i = 0; i < MEDIDAS; i++) printf("%s%.3f", i ? "," : "", (double)operaciones / (1e6 * tiempos[i]));
    puts("]}");
}
#endif

/* Una sola salida de error para liberar solo los objetos ya creados. */
#define EXIGIR(cond, mensaje) do { if (!(cond)) { error = (mensaje); goto fin; } } while (0)
#define VK(accion) do { estado = (accion); EXIGIR(estado == VK_SUCCESS, #accion); } while (0)

static int ejecutar(void) {
    VkInstance instancia = VK_NULL_HANDLE;
    VkDevice d = VK_NULL_HANDLE;
    VkPhysicalDevice fisico = VK_NULL_HANDLE;
    VkPhysicalDeviceProperties gpu = {0};
    VkQueue cola;
    VkCommandPool comandos = VK_NULL_HANDLE;
    VkCommandBuffer cmd;
    VkShaderModule shader = VK_NULL_HANDLE;
    VkPipelineLayout layout = VK_NULL_HANDLE;
    VkPipeline pipeline = VK_NULL_HANDLE;
    VkDescriptorSetLayout formato = VK_NULL_HANDLE;
    VkDescriptorPool descriptores = VK_NULL_HANDLE;
    VkDescriptorSet conjunto;
    VkBuffer buffer = VK_NULL_HANDLE;
    VkDeviceMemory memoria = VK_NULL_HANDLE;
    VkQueryPool consultas = VK_NULL_HANDLE;
    VkFence cerca = VK_NULL_HANDLE;
    void *mapa = NULL;
    const char *error = NULL, *seleccion = NULL;
    VkResult estado = VK_SUCCESS;
    uint32_t cuantos = 0, familia = UINT32_MAX, bits = 0, codigo[16384];
    double tiempos[MEDIDAS] = {0};
    float tabla[256], prioridad = 1.0f;
    char cpu[512], pci[16] = {0};
    const char *pedido = getenv("ANDROMEDA_PCI");
    procesador(cpu);
    VkApplicationInfo app = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
        .pApplicationName = "Andromeda FP32", .apiVersion = VK_API_VERSION_1_1};
    VkInstanceCreateInfo crear = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app};
    VK(vkCreateInstance(&crear, NULL, &instancia));
    VkPhysicalDevice dispositivos[64];
    VK(vkEnumeratePhysicalDevices(instancia, &cuantos, NULL));
    EXIGIR(cuantos && cuantos <= 64, "sin_dispositivos");
    VK(vkEnumeratePhysicalDevices(instancia, &cuantos, dispositivos));
    for (uint32_t i = 0; i < cuantos; i++) {
        VkPhysicalDeviceProperties p;
        vkGetPhysicalDeviceProperties(dispositivos[i], &p);
#ifdef FP32_VALIDAR_MESA
        const char *tipo = p.deviceType == VK_PHYSICAL_DEVICE_TYPE_CPU && strstr(p.deviceName, "llvmpipe") ? "CI" : NULL;
#else
        const char *tipo = identificar(&p, cpu);
#endif
        if (!tipo) continue;
        char direccion[16] = {0};
        bool confirmado = p.apiVersion >= VK_API_VERSION_1_1 && pci_de(dispositivos[i], direccion);
        if (pedido && (!confirmado || strcasecmp(pedido, direccion))) continue;
        EXIGIR(!fisico, "varias_780m");
        if (confirmado) memcpy(pci, direccion, sizeof pci);
        fisico = dispositivos[i];
        gpu = p;
        seleccion = tipo;
    }
    EXIGIR(fisico && seleccion, pedido ? "pci_sin_verificar" : "sin_780m");
    VkQueueFamilyProperties familias[64];
    cuantos = 64;
    vkGetPhysicalDeviceQueueFamilyProperties(fisico, &cuantos, familias);
    for (uint32_t i = 0; i < cuantos; i++) {
        if ((familias[i].queueFlags & VK_QUEUE_COMPUTE_BIT) && familias[i].queueCount &&
            familias[i].timestampValidBits >= 36 && familias[i].timestampValidBits <= 64) {
            familia = i;
            bits = familias[i].timestampValidBits;
            if (!(familias[i].queueFlags & VK_QUEUE_GRAPHICS_BIT)) break;
        }
    }
    EXIGIR(familia != UINT32_MAX && gpu.limits.timestampPeriod > 0, "sin_reloj_gpu");
    VkDeviceSize bytes = (VkDeviceSize)HILOS * CANALES * sizeof(float);
    EXIGIR(gpu.limits.maxComputeWorkGroupInvocations >= LOCAL && gpu.limits.maxComputeWorkGroupSize[0] >= LOCAL &&
           gpu.limits.maxComputeWorkGroupCount[0] >= GRUPOS && gpu.limits.maxStorageBufferRange >= bytes, "limites_vulkan");
    size_t tamano = leer_shader(codigo, sizeof codigo);
    EXIGIR(tamano, "shader_invalido");
    VkDeviceQueueCreateInfo q = {.sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, .queueFamilyIndex = familia,
        .queueCount = 1, .pQueuePriorities = &prioridad};
    VkDeviceCreateInfo logico = {.sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, .queueCreateInfoCount = 1, .pQueueCreateInfos = &q};
    VK(vkCreateDevice(fisico, &logico, NULL, &d));
    vkGetDeviceQueue(d, familia, 0, &cola);
    VkBufferCreateInfo b = {.sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO, .size = bytes,
                             .usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT, .sharingMode = VK_SHARING_MODE_EXCLUSIVE};
    VK(vkCreateBuffer(d, &b, NULL, &buffer));
    VkMemoryRequirements req;
    VkPhysicalDeviceMemoryProperties mem;
    vkGetBufferMemoryRequirements(d, buffer, &req);
    vkGetPhysicalDeviceMemoryProperties(fisico, &mem);
    uint32_t indice = UINT32_MAX;
    const VkMemoryPropertyFlags necesarias = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    for (uint32_t i = 0; i < mem.memoryTypeCount; i++) {
        VkMemoryPropertyFlags f = mem.memoryTypes[i].propertyFlags;
        if ((req.memoryTypeBits & (1u << i)) && (f & necesarias) == necesarias) {
            indice = i;
            if (f & VK_MEMORY_PROPERTY_HOST_CACHED_BIT) break;
        }
    }
    EXIGIR(indice != UINT32_MAX, "sin_memoria_compartida");
    VkMemoryAllocateInfo asignar = {.sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
        .allocationSize = req.size, .memoryTypeIndex = indice};
    VK(vkAllocateMemory(d, &asignar, NULL, &memoria));
    VK(vkBindBufferMemory(d, buffer, memoria, 0));
    VK(vkMapMemory(d, memoria, 0, bytes, 0, &mapa));

    VkDescriptorSetLayoutBinding enlace = {.binding = 0, .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
        .descriptorCount = 1, .stageFlags = VK_SHADER_STAGE_COMPUTE_BIT};
    VkDescriptorSetLayoutCreateInfo form = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,
        .bindingCount = 1, .pBindings = &enlace};
    VK(vkCreateDescriptorSetLayout(d, &form, NULL, &formato));
    VkDescriptorPoolSize recurso = {VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 1};
    VkDescriptorPoolCreateInfo pool = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO, .maxSets = 1,
        .poolSizeCount = 1, .pPoolSizes = &recurso};
    VK(vkCreateDescriptorPool(d, &pool, NULL, &descriptores));
    VkDescriptorSetAllocateInfo set = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
        .descriptorPool = descriptores, .descriptorSetCount = 1, .pSetLayouts = &formato};
    VK(vkAllocateDescriptorSets(d, &set, &conjunto));
    VkDescriptorBufferInfo destino = {.buffer = buffer, .range = bytes};
    VkWriteDescriptorSet escribir = {.sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = conjunto,
        .descriptorCount = 1, .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .pBufferInfo = &destino};
    vkUpdateDescriptorSets(d, 1, &escribir, 0, NULL);
    VkPushConstantRange constantes = {.stageFlags = VK_SHADER_STAGE_COMPUTE_BIT, .size = sizeof(Parametros)};
    VkPipelineLayoutCreateInfo pl = {.sType = VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
        .setLayoutCount = 1, .pSetLayouts = &formato, .pushConstantRangeCount = 1, .pPushConstantRanges = &constantes};
    VK(vkCreatePipelineLayout(d, &pl, NULL, &layout));
    VkShaderModuleCreateInfo sh = {.sType = VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO, .codeSize = tamano, .pCode = codigo};
    VK(vkCreateShaderModule(d, &sh, NULL, &shader));
    VkComputePipelineCreateInfo cp = {.sType = VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO, .layout = layout,
        .stage = {.sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,
                  .stage = VK_SHADER_STAGE_COMPUTE_BIT, .module = shader, .pName = "main"}};
    VK(vkCreateComputePipelines(d, VK_NULL_HANDLE, 1, &cp, NULL, &pipeline));

    VkCommandPoolCreateInfo pc = {.sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
        .queueFamilyIndex = familia, .flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT};
    VK(vkCreateCommandPool(d, &pc, NULL, &comandos));
    VkCommandBufferAllocateInfo ac = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
        .commandPool = comandos, .level = VK_COMMAND_BUFFER_LEVEL_PRIMARY, .commandBufferCount = 1};
    VK(vkAllocateCommandBuffers(d, &ac, &cmd));
    VkFenceCreateInfo fc = {.sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VK(vkCreateFence(d, &fc, NULL, &cerca));
    VkQueryPoolCreateInfo qc = {.sType = VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,
        .queryType = VK_QUERY_TYPE_TIMESTAMP, .queryCount = 2};
    VK(vkCreateQueryPool(d, &qc, NULL, &consultas));

    referencia(tabla);
    for (int i = -CALENTAMIENTO; i < MEDIDAS; i++) {
        Parametros p = parametros;
        p.semilla = (unsigned)(i + CALENTAMIENTO) * 17u;
        VkCommandBufferBeginInfo inicio = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
            .flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
        VK(vkResetCommandBuffer(cmd, 0));
        VK(vkBeginCommandBuffer(cmd, &inicio));
        vkCmdResetQueryPool(cmd, consultas, 0, 2);
        vkCmdBindPipeline(cmd, VK_PIPELINE_BIND_POINT_COMPUTE, pipeline);
        vkCmdBindDescriptorSets(cmd, VK_PIPELINE_BIND_POINT_COMPUTE, layout, 0, 1, &conjunto, 0, NULL);
        vkCmdPushConstants(cmd, layout, VK_SHADER_STAGE_COMPUTE_BIT, 0, sizeof p, &p);
        vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, consultas, 0);
        vkCmdDispatch(cmd, GRUPOS, 1, 1);
        vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, consultas, 1);
        VkMemoryBarrier leer = {.sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
            .srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT, .dstAccessMask = VK_ACCESS_HOST_READ_BIT};
        vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_PIPELINE_STAGE_HOST_BIT,
                             0, 1, &leer, 0, NULL, 0, NULL);
        VK(vkEndCommandBuffer(cmd));
        VkSubmitInfo envio = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO, .commandBufferCount = 1, .pCommandBuffers = &cmd};
        VK(vkResetFences(d, 1, &cerca));
        VK(vkQueueSubmit(cola, 1, &envio, cerca));
        estado = vkWaitForFences(d, 1, &cerca, VK_TRUE, 5000000000ull);
        if (estado == VK_TIMEOUT) {
            /* Nunca destruir un buffer que sigue en uso. El proceso termina
             * sin emitir mediciones y el SO recupera el contexto bloqueado. */
            puts("{\"ok\":false,\"error\":\"espera_gpu\"}");
            return 2;
        }
        EXIGIR(estado == VK_SUCCESS, "fallo_gpu");
        uint64_t t[2];
        VK(vkGetQueryPoolResults(d, consultas, 0, 2, sizeof t, t, sizeof *t, VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WAIT_BIT));
        double ms = tiempo_ms(t[0], t[1], bits, gpu.limits.timestampPeriod);
        EXIGIR(isfinite(ms) && ms > 0 && ms < 5000, "reloj_invalido");
        EXIGIR(correcto(mapa, tabla, p.semilla, HILOS), "calculo_incorrecto");
        if (i >= 0) tiempos[i] = ms;
    }
#ifdef FP32_VALIDAR_MESA
    EXIGIR(mediana(tiempos) > 0 && operaciones == 536870912, "fallo_ci");
    puts("{\"ok\":true,\"solo_validacion\":true}");
#else
    imprimir(gpu, seleccion, pci, tiempos);
#endif
fin:
    if (d) {
        if (mapa) vkUnmapMemory(d, memoria);
        vkDestroyFence(d, cerca, NULL);
        vkDestroyQueryPool(d, consultas, NULL);
        vkDestroyCommandPool(d, comandos, NULL);
        vkDestroyPipeline(d, pipeline, NULL);
        vkDestroyShaderModule(d, shader, NULL);
        vkDestroyPipelineLayout(d, layout, NULL);
        vkDestroyDescriptorPool(d, descriptores, NULL);
        vkDestroyDescriptorSetLayout(d, formato, NULL);
        vkDestroyBuffer(d, buffer, NULL);
        vkFreeMemory(d, memoria, NULL);
        vkDestroyDevice(d, NULL);
    }
    if (instancia) vkDestroyInstance(instancia, NULL);
    if (error) printf("{\"ok\":false,\"error\":\"%s\",\"vk\":%d}\n", error, (int)estado);
    return error ? 2 : 0;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--autoprueba")) {
        bool ok = autoprueba();
        puts(ok ? "{\"ok\":true,\"autoprueba\":true}" : "{\"ok\":false,\"error\":\"autoprueba\"}");
        return ok ? 0 : 2;
    }
    if (argc != 2 || strcmp(argv[1], "--json")) {
        fputs("andromeda-fp32 --json | --autoprueba\n", stderr);
        return 2;
    }
    return ejecutar();
}
