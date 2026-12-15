const {test}=require("node:test");
const assert=require("node:assert/strict");
const {project,inverse}=require("../jolt/web/map.js");
for(const [lat,lon] of [[25.7617,-80.1918],[0,0],[51.5,-.12],[-33.86,151.2],[84,179.9],[-84,-179.9]]){
 test("round trip "+lat+","+lon,()=>{
  const [a,b]=inverse(...project(lat,lon,11),11);
  assert.ok(Math.abs(a-lat)<1e-7);assert.ok(Math.abs(b-lon)<1e-7);
 });
}
test("world wraps",()=>{
 assert.equal(inverse(0,128,0)[1],-180);
 assert.equal(inverse(256,128,0)[1],-180);
 assert.equal(inverse(128,128,0)[1],0);
});
