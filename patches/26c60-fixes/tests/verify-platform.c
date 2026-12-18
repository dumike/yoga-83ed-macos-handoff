// Local, read-only 83ED diagnostic for macOS 26C60 with Command Line Tools.
// xcrun clang -framework CoreFoundation -framework IOKit verify-platform.c -o verify-platform
#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/IOKitLib.h>
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    io_registry_entry_t root=IORegistryEntryFromPath(kIOMainPortDefault,"IODeviceTree:/");
    if (!root) return 2;
    CFTypeRef prop=IORegistryEntryCreateCFProperty(root,CFSTR("platform-name"),kCFAllocatorDefault,0);
    IOObjectRelease(root);
    static const char name[]="x1e80100";
    int dt=prop && CFGetTypeID(prop)==CFDataGetTypeID() &&
        CFDataGetLength((CFDataRef)prop)==sizeof name &&
        !memcmp(CFDataGetBytePtr((CFDataRef)prop),name,sizeof name);
    if(prop) CFRelease(prop);
    void *lib=dlopen("/usr/lib/libMobileGestalt.dylib",RTLD_LOCAL|RTLD_LAZY);
    if (!lib) return 3;
    CFTypeRef (*get)(CFStringRef)=dlsym(lib,"MGCopyAnswer");
    if(!get) return 4;
    CFTypeRef answer=get(CFSTR("HardwarePlatform"));
    int ok=answer && CFGetTypeID(answer)==CFStringGetTypeID() &&
        CFStringCompare((CFStringRef)answer,CFSTR("x1e80100"),0)==kCFCompareEqualTo;
    if (answer) CFRelease(answer);
    printf("Root platform-name %s, HardwarePlatform %s\n",dt?"pass":"fail",ok?"pass":"fail");
    return (dt && ok)?0:1;
}
