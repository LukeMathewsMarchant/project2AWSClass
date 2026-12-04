import re
p='template.yaml'
s=open(p).read()
s=re.sub(r'          # AWS managed policy "CachingOptimized"\n          CachePolicyId: [0-9a-f-]+\n','          CachePolicyId: !Ref SiteCachePolicy\n',s)
if 'SiteCachePolicy:' not in s:
    res='''  SiteCachePolicy:
    Type: AWS::CloudFront::CachePolicy
    Properties:
      CachePolicyConfig:
        Name: !Sub "${AWS::StackName}-site-cache"
        DefaultTTL: 86400
        MinTTL: 1
        MaxTTL: 31536000
        ParametersInCacheKeyAndForwardedToOrigin:
          EnableAcceptEncodingGzip: true
          EnableAcceptEncodingBrotli: true
          CookiesConfig: { CookieBehavior: none }
          HeadersConfig: { HeaderBehavior: none }
          QueryStringsConfig: { QueryStringBehavior: none }

'''
    s=s.replace('  SiteBucketPolicy:\n',res+'  SiteBucketPolicy:\n',1)
open(p,'w').write(s)
print('patched' if 'CachePolicyId: !Ref SiteCachePolicy' in s else 'PATCH FAILED')
