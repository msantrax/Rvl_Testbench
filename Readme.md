## Sandbox to the Rvl TestBench - Seed to AI architecture research



This repo holds the (crude) code to serve as seed & canary to be used as proof of concept of architecture ideas during of AI interactions.



### 170126:1600

- A hypothetical backend server was created with messy code, a first commit was done.
- Repo uploaded to Github.
- The Past AI activities done using Gemini were removed.
- Ports are hardcoded to : 8888 at the Socket Level -> so use `rlwrap nc 127.0.0.1 8888` to have an extremely insecure and crude terminal -> use 5000 at REST level -> only '/' using Flask development mode (no uvicorn so far)
- Connection with Postgress DB server will fail -> TODO: add the server into a Docker container (or better use SQLite)
- Numpy references @ Scanner class was removed due his dependency of AVX instructions not available at this CPU -> not need so far, we can live with it.
- 

