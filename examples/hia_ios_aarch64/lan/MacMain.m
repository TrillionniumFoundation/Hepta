#import "HiaLan.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

static HIA_HOST BOOL emit(NSString *event,NSError *error) {
    NSError *observationError=nil;NSDictionary *snapshot=HIALanSnapshot(&observationError);
    NSDictionary *record=@{@"event":event,@"status":error?@"REFUSED":@"OK",
        @"snapshot":snapshot?:NSNull.null,@"error":error.localizedDescription?:observationError.localizedDescription?:NSNull.null};
    NSData *raw=[NSJSONSerialization dataWithJSONObject:record options:(NSJSONWritingSortedKeys|NSJSONWritingWithoutEscapingSlashes) error:NULL];
    if(!raw || fwrite(raw.bytes,1,raw.length,stdout)!=raw.length || fputc('\n',stdout)==EOF || fflush(stdout))return NO;
    return YES;
}
HIA_HOST int main(int argc,char **argv) {@autoreleasepool {
    if(argc!=5 && argc!=6){fprintf(stderr,"usage: hia-ios-lan-component PRIVATE_DIRECTORY APP_INPUT_JSON new|resume|inspect ADDRESS_OR_DASH [MAC_FAULT_POINT]\n");return 64;}
    NSError *error=nil;NSString *directory=[NSString stringWithUTF8String:argv[1]];
    NSData *manifest=[NSData dataWithContentsOfFile:[NSString stringWithUTF8String:argv[2]] options:0 error:&error];
    if(!manifest || !HIALanOpen(directory,manifest,&error)){fprintf(stderr,"OPEN_REFUSED: %s\n",error.localizedDescription.UTF8String);return 2;}
#if HIA_LAN_COMPONENT_CONTROLS
    if(argc==6&&!HIALanTestFault([NSString stringWithUTF8String:argv[5]],&error)){HIALanClose();return 3;}
#else
    if(argc==6){HIALanClose();return 3;}
#endif
    if(!strcmp(argv[3],"new")){if(!HIALanStart([NSString stringWithUTF8String:argv[4]],&error))goto refused;}
    else if(!strcmp(argv[3],"resume")){if(strcmp(argv[4],"-") || !HIALanResume(&error))goto refused;}
    else if(strcmp(argv[3],"inspect") || strcmp(argv[4],"-")){HIALanClose();return 64;}
    if(!emit(@"OPENED",nil)){HIALanClose();return 4;}
    char line[64];
    while(fgets(line,sizeof(line),stdin)){@autoreleasepool {
        error=nil;
        if(!strcmp(line,"snapshot\n")){if(!emit(@"SNAPSHOT",nil))break;}
        else if(!strcmp(line,"pause\n")){HIALanPause(&error);if(!emit(@"PAUSED",error))break;}
        else if(!strcmp(line,"start\n")){HIALanStart(@"127.0.0.1",&error);if(!emit(@"STARTED",error))break;}
        else if(!strcmp(line,"resume\n")){HIALanResume(&error);if(!emit(@"RESUMED",error))break;}
        else if(!strcmp(line,"stop\n")){HIALanStop(&error);if(!emit(@"STOPPED",error))break;}
        else if(!strcmp(line,"quit\n")){HIALanPause(&error);emit(@"CLOSED",error);HIALanClose();return error?5:0;}
        else {fprintf(stderr,"CONTROL_REFUSED\n");HIALanClose();return 65;}
    }}
    HIALanClose();return 0;
refused:
    fprintf(stderr,"SESSION_REFUSED: %s\n",error.localizedDescription.UTF8String);
    HIALanClose();return 3;
}}
