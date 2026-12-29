#import <Foundation/Foundation.h>
#import <Vision/Vision.h>
#import <CoreVideo/CoreVideo.h>
#include <stdio.h>
#include <stdlib.h>
int main(){
 @autoreleasepool{
 const int w=512,h=288;size_t stride=w*4;
 void *bytes=malloc(stride*h);
 int n=0;
 while(fread(bytes,stride,h,stdin)==h){
 @autoreleasepool{
 CVPixelBufferRef buf=0;
 CVPixelBufferCreateWithBytes(NULL,w,h,kCVPixelFormatType_32BGRA,bytes,stride,NULL,NULL,NULL,&buf);
 VNDetectFaceRectanglesRequest *r=[[VNDetectFaceRectanglesRequest alloc] init];
 VNImageRequestHandler *hnd=[[VNImageRequestHandler alloc] initWithCVPixelBuffer:buf options:@{}];
 NSError *err=nil;
 [hnd performRequests:@[r] error:&err];
 if(err) {NSLog(@"%@",err);return 2;}
 printf("%d",n++);
 for(VNFaceObservation *v in r.results){
 CGRect b=v.boundingBox;
 printf(" %.4f %.4f %.4f %.4f",CGRectGetMidX(b),1-CGRectGetMidY(b),b.size.width,b.size.height);
 }
 puts("");CVPixelBufferRelease(buf);
 }
 }
 free(bytes);
 }
 return 0;
}
