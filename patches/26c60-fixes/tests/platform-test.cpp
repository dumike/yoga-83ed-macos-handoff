#include <cassert>
#include <cstring>
void IOLog(const char*) {}
struct Fake {
 const char *value; int count; bool allow;
 const char* getProperty(const char* name) {assert(!strcmp(name,"platform-name")); return value;}
 bool setProperty(const char*name,void*bytes,unsigned n) {
  assert(!strcmp(name,"platform-name"));count++;
  assert(n==9 && !memcmp(bytes,"x1e80100",9));
  if(allow)value="x1e80100";
  return allow;
 }
};
void apply(Fake*provider){
  // Board-specific DT fallback. MobileGestalt reads this root OSData for
  // HardwarePlatform. SiriTTS compares its result without a null check.
  // Keep any firmware-provided value, the board identity and /arm-io intact.
  if (provider->getProperty ("platform-name") == nullptr) {
    char boardPlatform[] = "x1e80100";
    if (!provider->setProperty ("platform-name", boardPlatform, sizeof (boardPlatform))) {
      IOLog ("ArmDTPlatform: platform-name unavailable\n");
    }
  }

}
int main(){
 Fake a={nullptr,0,true},b={"provided",0,true},c={nullptr,0,false};
 apply(&a);apply(&a);apply(&b);apply(&c);
 assert(a.count==1&&!strcmp(a.value,"x1e80100"));
 assert(!b.count&&!strcmp(b.value,"provided"));
 assert(c.count==1&&!c.value);
}