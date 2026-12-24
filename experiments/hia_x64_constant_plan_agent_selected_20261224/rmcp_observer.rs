// Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
// Compile with the original locked rmcp 3.9.0 codec, without a Runtime fork.
use base64::{Engine, engine::general_purpose::STANDARD};
use rmcp::model::{CallToolResult, ClientJsonRpcMessage, ClientRequest, InitializeResult, ListToolsResult, ServerJsonRpcMessage};
use serde_json::{Value, json};
fn main() {
    let path = std::env::args().nth(1).expect("transcript argument");
    let transcript: Value = serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
    let mut counts = [0_u64; 4];
    for row in transcript.as_array().unwrap() {
        let request = STANDARD.decode(row["request_base64"].as_str().unwrap()).unwrap();
        let response = STANDARD.decode(row["response_base64"].as_str().unwrap()).unwrap();
        let r: Value = serde_json::from_slice(&response).unwrap();
        if r.get("result").is_none() { continue; }
        let q: Value = serde_json::from_slice(&request).unwrap();
        let typed_q: ClientJsonRpcMessage = serde_json::from_slice(&request).unwrap();
        let typed_r: ServerJsonRpcMessage = serde_json::from_slice(&response).unwrap();
        let typed_q_value = serde_json::to_value(typed_q.clone()).unwrap();
        let typed_r_value = serde_json::to_value(typed_r).unwrap();
        assert_eq!(q["id"], typed_q_value["id"]);
        assert_eq!(q["id"], r["id"]);
        assert_eq!(r["id"], typed_r_value["id"]);
        let (req,_) = typed_q.into_request().unwrap();
        match req {
            ClientRequest::InitializeRequest(_) => {
                let typed: InitializeResult = serde_json::from_value(r["result"].clone()).unwrap();
                let result = serde_json::to_value(typed).unwrap();
                assert_eq!(result["protocolVersion"], r["result"]["protocolVersion"]);
                assert_eq!(result["capabilities"], r["result"]["capabilities"]);
                assert_eq!(result["serverInfo"], r["result"]["serverInfo"]);
                counts[0]+=1;
            }
            ClientRequest::ListToolsRequest(_) => {
                let typed: ListToolsResult = serde_json::from_value(r["result"].clone()).unwrap();
                let result = serde_json::to_value(typed).unwrap();
                assert_eq!(result["tools"], r["result"]["tools"]);
                counts[1]+=1;
            }
            ClientRequest::CallToolRequest(_) => {
                assert_eq!(typed_q_value["params"]["arguments"],q["params"]["arguments"]);
                let typed: CallToolResult = serde_json::from_value(r["result"].clone()).unwrap();
                assert_eq!(typed.structured_content.as_ref().unwrap(), &r["result"]["structuredContent"]);
                assert_eq!(typed.is_error.unwrap(),r["result"]["isError"].as_bool().unwrap());
                assert_eq!(typed_r_value["result"]["structuredContent"],r["result"]["structuredContent"]);
                counts[2]+=1;
            }
            ClientRequest::PingRequest(_) => counts[3]+=1,
            _=>panic!("unexpected successful request"),
        }
    }
    assert!(counts[0]>=1 && counts[1]>=1 && counts[2]>=31 && counts[3]>=1);
    println!("{}",json!({"rmcp_locked_version":"3.9.0","initialize":counts[0],"list_tools":counts[1],
        "call_tool_exact_structured_output":counts[2],"ping":counts[3],"total":counts.iter().sum::<u64>()}));
}
