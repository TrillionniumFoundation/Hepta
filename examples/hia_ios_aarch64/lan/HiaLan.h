#import <Foundation/Foundation.h>
#define HIA_HOST __attribute__((section("__TEXT,__hia_host,regular,pure_instructions"),noinline))
HIA_HOST BOOL HIALanOpen(NSString *directory, NSData *manifest, NSError **error);
HIA_HOST NSDictionary *HIALanStart(NSString *address, NSError **error);
HIA_HOST NSDictionary *HIALanResume(NSError **error);
HIA_HOST NSDictionary *HIALanSnapshot(NSError **error);
HIA_HOST BOOL HIALanPause(NSError **error);
HIA_HOST BOOL HIALanStop(NSError **error);
HIA_HOST void HIALanClose(void);
#if HIA_LAN_COMPONENT_CONTROLS
HIA_HOST BOOL HIALanTestFault(NSString *point, NSError **error);
#endif
