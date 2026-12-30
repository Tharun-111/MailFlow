import test from "node:test";
import assert from "node:assert/strict";
import {demoFetch,demoCsv} from "./demo-api.js";
test("fictional data, CRUD, preview, simulated send and audit", async()=>{
  assert.equal((await demoFetch("/students/stats/")).total,3);
  await assert.rejects(demoFetch("/students/",{method:"POST",body:JSON.stringify({name:"Test",email:"real@example.com"})}));
  const s=await demoFetch("/students/",{method:"POST",body:JSON.stringify({name:"Fictional",email:"demo@example.test"})});
  assert.equal(s.id,4);
  await demoFetch("/emails/trigger/send_single/",{method:"POST",body:JSON.stringify({student_id:s.id,email_type:"review_feedback",attach_pdf:"certificate"})});
  assert.equal((await demoFetch("/logs/")).results[0].has_attachment,false);
  assert.match(demoCsv(),/SIMULATED/);
  assert.equal((await demoFetch("/logs/analytics/")).total,1);
  await demoFetch("/students/4/",{method:"DELETE"});
  assert.equal((await demoFetch("/students/stats/")).total,3);
  assert.match((await demoFetch("/emails/templates/1/preview/")).body,/Sample learner/);
});
