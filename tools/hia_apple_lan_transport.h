#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN
typedef NSDictionary * _Nonnull (^HIALanRun)(NSString *key, NSDictionary *identity);
typedef NSDictionary * _Nonnull (^HIALanReceipt)(NSString *key);
typedef NSDictionary * _Nonnull (^HIALanStatus)(void);
typedef void (^HIALanEvent)(NSDictionary *event);

/* Foreground transport only. This class does not supply a hard native CPU,
 * wall-clock or address-space owner. Business receipt custody belongs to the
 * supplied journal callbacks, not to a successful TCP acknowledgement. */
@interface HIALanTransport : NSObject
+ (NSDictionary *)createSessionAtDirectory:(NSString *)directory
                                 bindIPv4:(NSString *)address
                                     port:(NSUInteger)port
                          lifetimeSeconds:(NSUInteger)lifetime
                          connectionLimit:(NSUInteger)limit;
- (instancetype)initWithDirectory:(NSString *)directory
                             run:(HIALanRun)run
                         receipt:(HIALanReceipt)receipt
                          status:(HIALanStatus)status
                           event:(nullable HIALanEvent)event;
- (NSDictionary *)connectionInformation; /* Deliberately excludes the HMAC key. */
- (NSDictionary *)serve;                 /* Serial, blocking, bounded admission. */
- (void)requestStop;                     /* Retains the original session deadline. */
@end
NS_ASSUME_NONNULL_END
