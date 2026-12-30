const types = ["review_feedback","weekly_schedule","offer_letter","certificate","first_review","task_allocation","review_reminder","hold"];
const initialStudents = [
  {id:1,name:"Sample learner A",email:"learner.a@example.test",status:"active",course:"Python",batch:"Demo A",mentor:"Sample mentor",review_date:"2027-01-08"},
  {id:2,name:"Sample learner B",email:"learner.b@example.test",status:"selected",course:"Web development",batch:"Demo A",mentor:"Sample mentor"},
  {id:3,name:"Sample learner C",email:"learner.c@example.test",status:"completed",course:"Data analysis",batch:"Demo B",mentor:"Sample mentor"}
];
let students = structuredClone(initialStudents);
let templates = types.map((type,id)=>({id:id+1,type,name:type.replaceAll("_"," "),subject:"Sample "+type.replaceAll("_"," "),body:"Hello {{name}},\nThis is an example of a "+type.replaceAll("_"," ")+" message for {{course}}.\nRegards, Demo Team",is_active:true}));
let logs=[];
let nextStudentId=4;
let nextLogId=1;
const copy=x=>structuredClone(x);
const selectPage=(items,q)=>({count:items.length,results:items.slice((Number(q.get("page")||1)-1)*20,(Number(q.get("page")||1)-1)*20+Number(q.get("page_size")||20))});
const renderTemplate=(text,s)=>String(text||"").replace(/\{\{(\w+)\}\}/g,(_,key)=>String({date:"2027-01-08",...s}[key]??"—"));
function simulate(s,b){
  const t=templates.find(x=>x.type===b.email_type);
  if(!t)throw Error("Select a template");
  logs.unshift({id:nextLogId++,student_name:s.name,recipient_email:s.email,email_type:t.type,status:"sent",subject:"[SIMULATED] "+renderTemplate(t.subject,s),has_attachment:false,sent_at:new Date().toISOString(),retry_count:0});
}
export async function demoFetch(path,opts={}){
  const url = new URL(path,"https://local.invalid"), q=url.searchParams,p=url.pathname,m=opts.method??"GET",b=opts.body?JSON.parse(opts.body):{};
  if(p==="/students/stats/"){return {total:students.length,by_status:Object.fromEntries(["active","on_hold","selected","rejected","completed"].map(s=>[s,students.filter(x=>x.status===s).length]))};}
  if(p==="/students/"){
    if(m==="POST"){if(!String(b.name||"").trim()||!String(b.email||"").endsWith("@example.test"))throw Error("Use a fictional name and an @example.test email");const x={...b,id:nextStudentId++,status:b.status||"active"};students.push(x);return copy(x);}
    const search=(q.get("search")||"").toLowerCase();return copy(selectPage(students.filter(x=>(!q.get("status")||x.status===q.get("status"))&&[x.name,x.email,x.batch].join(" ").toLowerCase().includes(search)),q));
  }
  let match=p.match(/^\/students\/(\d+)\/$/);
  if(match){let i=students.findIndex(s=>s.id===Number(match[1]));if(i<0)throw Error("Student not found");if(m==="DELETE"){students.splice(i,1);return {};}if(m==="PUT"){if(!String(b.name||"").trim()||!String(b.email||"").endsWith("@example.test"))throw Error("Use fictional details and an @example.test email");students[i]={...students[i],...b,id:students[i].id};return copy(students[i]);}}
  if(p==="/emails/templates/")return copy(templates);
  match=p.match(/^\/emails\/templates\/(\d+)\/(.*)$/);
  if(match){let t=templates.find(x=>x.id===Number(match[1]));if(!t)throw Error("Template not found");
    if(m==="PUT"&&!match[2]){Object.assign(t,{name:b.name,subject:b.subject,body:b.body,is_active:b.is_active});return copy(t);}
    if(match[2]==="preview/")return {subject:renderTemplate(t.subject,students[0]||initialStudents[0]),body:renderTemplate(t.body,students[0]||initialStudents[0])};
    if(match[2]==="improve_with_ai/")return {improved:"[Offline sample suggestion; no AI model called]\n"+t.body.trim().replace(/\n{3,}/g,"\n\n")};
    if(match[2]==="detect_tone/")return {tone:"Sample only (AI not connected)"};
  }
  if(p==="/emails/trigger/send_single/"){const s=students.find(x=>x.id===b.student_id);if(!s)throw Error("Select student");simulate(s,b);return {message:"Simulation recorded. No email or PDF was transmitted.",task_id:"demo-"+(nextLogId-1)};}
  if(p==="/emails/trigger/send_to_status_group/"){const group=students.filter(s=>s.status===b.status);group.forEach(s=>simulate(s,b));return {message:"Simulation recorded. No messages were transmitted.",count:group.length};}
  if(/^\/emails\/trigger\/ai_feedback\/\d+\/$/.test(p))return {feedback:"Offline example: Review the project requirements, document progress, and include test evidence. No external model called."};
  if(p==="/logs/") return copy(selectPage(logs.filter(x=>(!q.get("status")||x.status===q.get("status"))&&(!q.get("email_type")||x.email_type===q.get("email_type"))),q));
  if(p==="/logs/analytics/")return {total:logs.length,sent:logs.length,failed:0,last_7_days:logs.length,success_rate:logs.length?100:0,trend:[{sent:logs.length,failed:0}],by_type:types.map(email_type=>({email_type,count:logs.filter(x=>x.email_type===email_type).length,sent:logs.filter(x=>x.email_type===email_type).length})).filter(x=>x.count)};
  throw Error("Unavailable in offline portfolio demo");
}
export function demoCsv(){
  const cols=["student_name","recipient_email","email_type","status","subject","sent_at"];
  const field=x=>'"'+String(x??"").replace(/^[=+@-]/,"'"+String(x??"")[0]).replaceAll('"','""')+'"';
  return [cols.join(","),...logs.map(row=>cols.map(c=>field(row[c])).join(","))].join("\n");
}
