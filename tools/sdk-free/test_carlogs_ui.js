'use strict';
const assert=require('assert'),path=require('path');
const {Page,COLLECT_MS}=require(path.resolve(__dirname,'darkmuse/dist/adam_carlogs/source/javascript/page.js'));
let now=0,p=new Page({clock:()=>now});assert.equal(p.state(),'confirm');assert(p.buttons().BTN_COLLECT);p.collecting();assert(p.buttons().BTN_OFF); now+=COLLECT_MS+1;assert.equal(p.state(),'error');
p.event({ev:'carlogs',state:'ready',url:'not-a-url',expires:600});assert.equal(p.st.url,null);assert(p.lines()[0].text.includes('Waiting'));
p.event({ev:'carlogs',state:'ready',url:'http://192.0.2.1:8473/#'+'0'.repeat(32),expires:600});assert.equal(p.minutes(),10);assert(p.lines()[2].text.includes('review it locally'));
p.event({ev:'carlogs',state:'done'});assert.equal(p.state(),'done');assert.equal(p.st.url,null);console.log('10 built UI checks passed (mock state only)');
