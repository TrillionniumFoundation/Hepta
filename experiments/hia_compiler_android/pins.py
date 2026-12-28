"""Known Linux x86-64 images from the reviewed M3, Agent and planner runs."""
AGENT = {
    "compiler": "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60",
    "frame": "285d3740d8593cfd7f3ceb967d266bb48dbb902d09d6ae2a67f7d9ef43d251ea",
    "packer": "7c5d38d0292a5d0cd40e00512b7043379a5f6f756d257f9c2a8e261aa9a99288",
    "flat": "c0741c1214d58e4af2bcb2dbb51027585c329ae61f0689162f8a89982cca20f0",
    "elf": "856609eaee76c54f2e11013c2853db5398c25b3525ae1d5f90a3d8e0fcef71ec",
    "exec": "66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2",
}
MUTATION = [
    "9dd1c61dd12aac2d36680839a70b4d9847de9db8eea87b68f0dc833acebe660a",
    "3a4d38c179862df59622fe05f3a0ace6ed10be037e8a61798ea67b835d11fb83",
    "3a4d38c179862df59622fe05f3a0ace6ed10be037e8a61798ea67b835d11fb83",
]
PINS = {
    **AGENT, "edited": MUTATION[0],
    "selfhost": "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96",
    "object": "223fbfbb92e1c1f3eabdef1fb3ba9bef935cd046fe269c6787c90ce60fee3daa",
    "partition": "9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f",
}
