"""Exact line discovery with unchanged compiler and disposable-child limits."""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import struct
import tempfile
import unittest
from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools import generate_hia_selfhost as generator

PREVIOUS_DISCOVER_JSON = "{\"blocks\":[{\"id\":\"b0\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":0},\"op\":\"const\",\"out\":[{\"name\":\"v2\",\"type\":\"u64\"}]},{\"args\":[\"v1\",\"v2\"],\"attrs\":{\"function\":\"f39\"},\"op\":\"call\",\"out\":[{\"name\":\"v3\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":8},\"op\":\"const\",\"out\":[{\"name\":\"v4\",\"type\":\"u64\"}]},{\"args\":[\"v1\",\"v4\"],\"attrs\":{\"function\":\"f39\"},\"op\":\"call\",\"out\":[{\"name\":\"v5\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":16},\"op\":\"const\",\"out\":[{\"name\":\"v6\",\"type\":\"u64\"}]},{\"args\":[\"v1\",\"v6\"],\"attrs\":{\"function\":\"f37\"},\"op\":\"call\",\"out\":[{\"name\":\"v7\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":24},\"op\":\"const\",\"out\":[{\"name\":\"v8\",\"type\":\"u64\"}]},{\"args\":[\"v1\",\"v8\"],\"attrs\":{\"function\":\"f39\"},\"op\":\"call\",\"out\":[{\"name\":\"v9\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":32},\"op\":\"const\",\"out\":[{\"name\":\"v10\",\"type\":\"u64\"}]},{\"args\":[\"v10\"],\"attrs\":{\"mode\":\"wrap\"},\"op\":\"int.cast\",\"out\":[{\"name\":\"v11\",\"type\":\"usize\"}]},{\"args\":[\"v1\",\"v11\"],\"attrs\":{},\"op\":\"buffer.load\",\"out\":[{\"name\":\"v12\",\"type\":\"u8\"}]},{\"args\":[\"v12\"],\"attrs\":{\"mode\":\"wrap\"},\"op\":\"int.cast\",\"out\":[{\"name\":\"v13\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":120},\"op\":\"const\",\"out\":[{\"name\":\"v14\",\"type\":\"u64\"}]},{\"args\":[\"v1\",\"v14\"],\"attrs\":{\"function\":\"f39\"},\"op\":\"call\",\"out\":[{\"name\":\"v15\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":488},\"op\":\"const\",\"out\":[{\"name\":\"v16\",\"type\":\"u64\"}]},{\"args\":[\"v1\",\"v16\",\"v2\"],\"attrs\":{\"function\":\"f36\"},\"op\":\"call\",\"out\":[{\"name\":\"v17\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":1},\"op\":\"const\",\"out\":[{\"name\":\"v18\",\"type\":\"u64\"}]}],\"params\":[{\"name\":\"v0\",\"type\":\"readbuf\"},{\"name\":\"v1\",\"type\":\"mutbuf\"}],\"term\":{\"args\":[\"v0\",\"v1\",\"v3\",\"v5\",\"v7\",\"v9\",\"v13\",\"v15\",\"v18\"],\"op\":\"jump\",\"target\":\"b1\"}},{\"id\":\"b1\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":1},\"op\":\"const\",\"out\":[{\"name\":\"v29\",\"type\":\"u64\"}]},{\"args\":[\"v27\",\"v29\"],\"attrs\":{},\"op\":\"compare.eq\",\"out\":[{\"name\":\"v30\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v19\",\"type\":\"readbuf\"},{\"name\":\"v20\",\"type\":\"mutbuf\"},{\"name\":\"v21\",\"type\":\"u64\"},{\"name\":\"v22\",\"type\":\"u64\"},{\"name\":\"v23\",\"type\":\"u64\"},{\"name\":\"v24\",\"type\":\"u64\"},{\"name\":\"v25\",\"type\":\"u64\"},{\"name\":\"v26\",\"type\":\"u64\"},{\"name\":\"v27\",\"type\":\"u64\"}],\"term\":{\"cond\":\"v30\",\"else\":{\"args\":[\"v19\",\"v20\",\"v21\",\"v22\",\"v23\",\"v24\",\"v25\",\"v26\",\"v27\"],\"target\":\"b2\"},\"op\":\"branch\",\"then\":{\"args\":[\"v19\",\"v20\",\"v21\",\"v22\",\"v23\",\"v24\",\"v25\",\"v26\",\"v27\",\"v30\"],\"target\":\"b3\"}}},{\"id\":\"b2\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":8},\"op\":\"const\",\"out\":[{\"name\":\"v53\",\"type\":\"u64\"}]},{\"args\":[\"v32\",\"v53\"],\"attrs\":{\"function\":\"f39\"},\"op\":\"call\",\"out\":[{\"name\":\"v54\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":313},\"op\":\"const\",\"out\":[{\"name\":\"v55\",\"type\":\"u64\"}]},{\"args\":[\"v54\",\"v55\"],\"attrs\":{},\"op\":\"compare.ne\",\"out\":[{\"name\":\"v56\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v31\",\"type\":\"readbuf\"},{\"name\":\"v32\",\"type\":\"mutbuf\"},{\"name\":\"v33\",\"type\":\"u64\"},{\"name\":\"v34\",\"type\":\"u64\"},{\"name\":\"v35\",\"type\":\"u64\"},{\"name\":\"v36\",\"type\":\"u64\"},{\"name\":\"v37\",\"type\":\"u64\"},{\"name\":\"v38\",\"type\":\"u64\"},{\"name\":\"v39\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v31\",\"v32\",\"v33\",\"v34\",\"v35\",\"v36\",\"v37\",\"v38\",\"v39\",\"v56\"],\"op\":\"jump\",\"target\":\"b3\"}},{\"id\":\"b3\",\"ops\":[],\"params\":[{\"name\":\"v42\",\"type\":\"readbuf\"},{\"name\":\"v43\",\"type\":\"mutbuf\"},{\"name\":\"v44\",\"type\":\"u64\"},{\"name\":\"v45\",\"type\":\"u64\"},{\"name\":\"v46\",\"type\":\"u64\"},{\"name\":\"v47\",\"type\":\"u64\"},{\"name\":\"v48\",\"type\":\"u64\"},{\"name\":\"v49\",\"type\":\"u64\"},{\"name\":\"v50\",\"type\":\"u64\"},{\"name\":\"v52\",\"type\":\"bool\"}],\"term\":{\"cond\":\"v52\",\"else\":{\"args\":[\"v42\",\"v43\",\"v44\",\"v45\",\"v46\",\"v47\",\"v48\",\"v49\",\"v50\"],\"target\":\"b4\"},\"op\":\"branch\",\"then\":{\"args\":[\"v42\",\"v43\",\"v44\",\"v45\",\"v46\",\"v47\",\"v48\",\"v49\",\"v50\",\"v52\"],\"target\":\"b5\"}}},{\"id\":\"b4\",\"ops\":[{\"args\":[\"v57\",\"v58\"],\"attrs\":{\"function\":\"f117\"},\"op\":\"call\",\"out\":[{\"name\":\"v79\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":0},\"op\":\"const\",\"out\":[{\"name\":\"v80\",\"type\":\"u64\"}]},{\"args\":[\"v79\",\"v80\"],\"attrs\":{},\"op\":\"compare.ne\",\"out\":[{\"name\":\"v81\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v57\",\"type\":\"readbuf\"},{\"name\":\"v58\",\"type\":\"mutbuf\"},{\"name\":\"v59\",\"type\":\"u64\"},{\"name\":\"v60\",\"type\":\"u64\"},{\"name\":\"v61\",\"type\":\"u64\"},{\"name\":\"v62\",\"type\":\"u64\"},{\"name\":\"v63\",\"type\":\"u64\"},{\"name\":\"v64\",\"type\":\"u64\"},{\"name\":\"v65\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v57\",\"v58\",\"v59\",\"v60\",\"v61\",\"v62\",\"v63\",\"v64\",\"v65\",\"v81\"],\"op\":\"jump\",\"target\":\"b5\"}},{\"id\":\"b5\",\"ops\":[],\"params\":[{\"name\":\"v68\",\"type\":\"readbuf\"},{\"name\":\"v69\",\"type\":\"mutbuf\"},{\"name\":\"v70\",\"type\":\"u64\"},{\"name\":\"v71\",\"type\":\"u64\"},{\"name\":\"v72\",\"type\":\"u64\"},{\"name\":\"v73\",\"type\":\"u64\"},{\"name\":\"v74\",\"type\":\"u64\"},{\"name\":\"v75\",\"type\":\"u64\"},{\"name\":\"v76\",\"type\":\"u64\"},{\"name\":\"v78\",\"type\":\"bool\"}],\"term\":{\"cond\":\"v78\",\"else\":{\"args\":[\"v68\",\"v69\",\"v70\",\"v71\",\"v72\",\"v73\",\"v74\",\"v75\",\"v76\",\"v78\"],\"target\":\"b7\"},\"op\":\"branch\",\"then\":{\"args\":[\"v68\",\"v69\",\"v70\",\"v71\",\"v72\",\"v73\",\"v74\",\"v75\",\"v76\"],\"target\":\"b6\"}}},{\"id\":\"b6\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":40},\"op\":\"const\",\"out\":[{\"name\":\"v104\",\"type\":\"u64\"}]},{\"args\":[\"v83\",\"v104\"],\"attrs\":{\"function\":\"f39\"},\"op\":\"call\",\"out\":[{\"name\":\"v105\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":0},\"op\":\"const\",\"out\":[{\"name\":\"v106\",\"type\":\"u64\"}]},{\"args\":[\"v105\",\"v106\"],\"attrs\":{},\"op\":\"compare.eq\",\"out\":[{\"name\":\"v107\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v82\",\"type\":\"readbuf\"},{\"name\":\"v83\",\"type\":\"mutbuf\"},{\"name\":\"v84\",\"type\":\"u64\"},{\"name\":\"v85\",\"type\":\"u64\"},{\"name\":\"v86\",\"type\":\"u64\"},{\"name\":\"v87\",\"type\":\"u64\"},{\"name\":\"v88\",\"type\":\"u64\"},{\"name\":\"v89\",\"type\":\"u64\"},{\"name\":\"v90\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v82\",\"v83\",\"v84\",\"v85\",\"v86\",\"v87\",\"v88\",\"v89\",\"v90\",\"v107\"],\"op\":\"jump\",\"target\":\"b7\"}},{\"id\":\"b7\",\"ops\":[],\"params\":[{\"name\":\"v93\",\"type\":\"readbuf\"},{\"name\":\"v94\",\"type\":\"mutbuf\"},{\"name\":\"v95\",\"type\":\"u64\"},{\"name\":\"v96\",\"type\":\"u64\"},{\"name\":\"v97\",\"type\":\"u64\"},{\"name\":\"v98\",\"type\":\"u64\"},{\"name\":\"v99\",\"type\":\"u64\"},{\"name\":\"v100\",\"type\":\"u64\"},{\"name\":\"v101\",\"type\":\"u64\"},{\"name\":\"v103\",\"type\":\"bool\"}],\"term\":{\"cond\":\"v103\",\"else\":{\"args\":[\"v93\",\"v94\",\"v95\",\"v96\",\"v97\",\"v98\",\"v99\",\"v100\"],\"target\":\"b9\"},\"op\":\"branch\",\"then\":{\"args\":[\"v93\",\"v94\",\"v95\",\"v96\",\"v97\",\"v98\",\"v99\",\"v100\",\"v101\"],\"target\":\"b8\"}}},{\"id\":\"b8\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":0},\"op\":\"const\",\"out\":[{\"name\":\"v128\",\"type\":\"u64\"}]},{\"args\":[\"v116\",\"v128\"],\"attrs\":{},\"op\":\"compare.eq\",\"out\":[{\"name\":\"v129\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v108\",\"type\":\"readbuf\"},{\"name\":\"v109\",\"type\":\"mutbuf\"},{\"name\":\"v110\",\"type\":\"u64\"},{\"name\":\"v111\",\"type\":\"u64\"},{\"name\":\"v112\",\"type\":\"u64\"},{\"name\":\"v113\",\"type\":\"u64\"},{\"name\":\"v114\",\"type\":\"u64\"},{\"name\":\"v115\",\"type\":\"u64\"},{\"name\":\"v116\",\"type\":\"u64\"}],\"term\":{\"cond\":\"v129\",\"else\":{\"args\":[\"v108\",\"v109\",\"v110\",\"v111\",\"v112\",\"v113\",\"v114\",\"v115\",\"v129\"],\"target\":\"b11\"},\"op\":\"branch\",\"then\":{\"args\":[\"v108\",\"v109\",\"v110\",\"v111\",\"v112\",\"v113\",\"v114\",\"v115\"],\"target\":\"b10\"}}},{\"id\":\"b9\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":0},\"op\":\"const\",\"out\":[{\"name\":\"v308\",\"type\":\"u64\"}]},{\"args\":[\"v119\",\"v308\",\"v120\"],\"attrs\":{\"function\":\"f38\"},\"op\":\"call\",\"out\":[{\"name\":\"v309\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":8},\"op\":\"const\",\"out\":[{\"name\":\"v310\",\"type\":\"u64\"}]},{\"args\":[\"v119\",\"v310\",\"v121\"],\"attrs\":{\"function\":\"f38\"},\"op\":\"call\",\"out\":[{\"name\":\"v311\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":16},\"op\":\"const\",\"out\":[{\"name\":\"v312\",\"type\":\"u64\"}]},{\"args\":[\"v119\",\"v312\",\"v122\"],\"attrs\":{\"function\":\"f36\"},\"op\":\"call\",\"out\":[{\"name\":\"v313\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":24},\"op\":\"const\",\"out\":[{\"name\":\"v314\",\"type\":\"u64\"}]},{\"args\":[\"v119\",\"v314\",\"v123\"],\"attrs\":{\"function\":\"f38\"},\"op\":\"call\",\"out\":[{\"name\":\"v315\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":32},\"op\":\"const\",\"out\":[{\"name\":\"v316\",\"type\":\"u64\"}]},{\"args\":[\"v316\"],\"attrs\":{\"mode\":\"wrap\"},\"op\":\"int.cast\",\"out\":[{\"name\":\"v317\",\"type\":\"usize\"}]},{\"args\":[\"v124\"],\"attrs\":{\"mode\":\"wrap\"},\"op\":\"int.cast\",\"out\":[{\"name\":\"v318\",\"type\":\"u8\"}]},{\"args\":[\"v119\",\"v317\",\"v318\"],\"attrs\":{},\"op\":\"buffer.store\",\"out\":[]},{\"args\":[],\"attrs\":{\"value\":120},\"op\":\"const\",\"out\":[{\"name\":\"v319\",\"type\":\"u64\"}]},{\"args\":[\"v119\",\"v319\",\"v125\"],\"attrs\":{\"function\":\"f38\"},\"op\":\"call\",\"out\":[{\"name\":\"v320\",\"type\":\"u64\"}]}],\"params\":[{\"name\":\"v118\",\"type\":\"readbuf\"},{\"name\":\"v119\",\"type\":\"mutbuf\"},{\"name\":\"v120\",\"type\":\"u64\"},{\"name\":\"v121\",\"type\":\"u64\"},{\"name\":\"v122\",\"type\":\"u64\"},{\"name\":\"v123\",\"type\":\"u64\"},{\"name\":\"v124\",\"type\":\"u64\"},{\"name\":\"v125\",\"type\":\"u64\"}],\"term\":{\"op\":\"ret\",\"values\":[\"v308\"]}},{\"id\":\"b10\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":8},\"op\":\"const\",\"out\":[{\"name\":\"v152\",\"type\":\"u64\"}]},{\"args\":[\"v131\",\"v152\"],\"attrs\":{\"function\":\"f39\"},\"op\":\"call\",\"out\":[{\"name\":\"v153\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":312},\"op\":\"const\",\"out\":[{\"name\":\"v154\",\"type\":\"u64\"}]},{\"args\":[\"v153\",\"v154\"],\"attrs\":{},\"op\":\"compare.eq\",\"out\":[{\"name\":\"v155\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v130\",\"type\":\"readbuf\"},{\"name\":\"v131\",\"type\":\"mutbuf\"},{\"name\":\"v132\",\"type\":\"u64\"},{\"name\":\"v133\",\"type\":\"u64\"},{\"name\":\"v134\",\"type\":\"u64\"},{\"name\":\"v135\",\"type\":\"u64\"},{\"name\":\"v136\",\"type\":\"u64\"},{\"name\":\"v137\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v130\",\"v131\",\"v132\",\"v133\",\"v134\",\"v135\",\"v136\",\"v137\",\"v155\"],\"op\":\"jump\",\"target\":\"b11\"}},{\"id\":\"b11\",\"ops\":[],\"params\":[{\"name\":\"v141\",\"type\":\"readbuf\"},{\"name\":\"v142\",\"type\":\"mutbuf\"},{\"name\":\"v143\",\"type\":\"u64\"},{\"name\":\"v144\",\"type\":\"u64\"},{\"name\":\"v145\",\"type\":\"u64\"},{\"name\":\"v146\",\"type\":\"u64\"},{\"name\":\"v147\",\"type\":\"u64\"},{\"name\":\"v148\",\"type\":\"u64\"},{\"name\":\"v151\",\"type\":\"bool\"}],\"term\":{\"cond\":\"v151\",\"else\":{\"args\":[\"v141\",\"v142\",\"v143\",\"v144\",\"v145\",\"v146\",\"v147\",\"v148\",\"v151\"],\"target\":\"b13\"},\"op\":\"branch\",\"then\":{\"args\":[\"v141\",\"v142\",\"v143\",\"v144\",\"v145\",\"v146\",\"v147\",\"v148\"],\"target\":\"b12\"}}},{\"id\":\"b12\",\"ops\":[{\"args\":[\"v156\",\"v157\"],\"attrs\":{\"function\":\"f117\"},\"op\":\"call\",\"out\":[{\"name\":\"v178\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":0},\"op\":\"const\",\"out\":[{\"name\":\"v179\",\"type\":\"u64\"}]},{\"args\":[\"v178\",\"v179\"],\"attrs\":{},\"op\":\"compare.eq\",\"out\":[{\"name\":\"v180\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v156\",\"type\":\"readbuf\"},{\"name\":\"v157\",\"type\":\"mutbuf\"},{\"name\":\"v158\",\"type\":\"u64\"},{\"name\":\"v159\",\"type\":\"u64\"},{\"name\":\"v160\",\"type\":\"u64\"},{\"name\":\"v161\",\"type\":\"u64\"},{\"name\":\"v162\",\"type\":\"u64\"},{\"name\":\"v163\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v156\",\"v157\",\"v158\",\"v159\",\"v160\",\"v161\",\"v162\",\"v163\",\"v180\"],\"op\":\"jump\",\"target\":\"b13\"}},{\"id\":\"b13\",\"ops\":[],\"params\":[{\"name\":\"v167\",\"type\":\"readbuf\"},{\"name\":\"v168\",\"type\":\"mutbuf\"},{\"name\":\"v169\",\"type\":\"u64\"},{\"name\":\"v170\",\"type\":\"u64\"},{\"name\":\"v171\",\"type\":\"u64\"},{\"name\":\"v172\",\"type\":\"u64\"},{\"name\":\"v173\",\"type\":\"u64\"},{\"name\":\"v174\",\"type\":\"u64\"},{\"name\":\"v177\",\"type\":\"bool\"}],\"term\":{\"cond\":\"v177\",\"else\":{\"args\":[\"v167\",\"v168\",\"v169\",\"v170\",\"v171\",\"v172\",\"v173\",\"v174\"],\"target\":\"b16\"},\"op\":\"branch\",\"then\":{\"args\":[\"v167\",\"v168\",\"v169\",\"v170\",\"v171\",\"v172\",\"v173\",\"v174\"],\"target\":\"b14\"}}},{\"id\":\"b14\",\"ops\":[{\"args\":[\"v181\",\"v182\"],\"attrs\":{\"function\":\"f30\"},\"op\":\"call\",\"out\":[{\"name\":\"v201\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":1},\"op\":\"const\",\"out\":[{\"name\":\"v202\",\"type\":\"u64\"}]},{\"args\":[\"v181\",\"v182\",\"v202\"],\"attrs\":{\"function\":\"f118\"},\"op\":\"call\",\"out\":[{\"name\":\"v203\",\"type\":\"u64\"}]}],\"params\":[{\"name\":\"v181\",\"type\":\"readbuf\"},{\"name\":\"v182\",\"type\":\"mutbuf\"},{\"name\":\"v183\",\"type\":\"u64\"},{\"name\":\"v184\",\"type\":\"u64\"},{\"name\":\"v185\",\"type\":\"u64\"},{\"name\":\"v186\",\"type\":\"u64\"},{\"name\":\"v187\",\"type\":\"u64\"},{\"name\":\"v188\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v181\",\"v182\",\"v183\",\"v184\",\"v185\",\"v186\",\"v187\",\"v188\"],\"op\":\"jump\",\"target\":\"b16\"}},{\"id\":\"b16\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":0},\"op\":\"const\",\"out\":[{\"name\":\"v214\",\"type\":\"u64\"}]},{\"args\":[\"v205\",\"v214\"],\"attrs\":{\"function\":\"f39\"},\"op\":\"call\",\"out\":[{\"name\":\"v215\",\"type\":\"u64\"}]}],\"params\":[{\"name\":\"v204\",\"type\":\"readbuf\"},{\"name\":\"v205\",\"type\":\"mutbuf\"},{\"name\":\"v206\",\"type\":\"u64\"},{\"name\":\"v207\",\"type\":\"u64\"},{\"name\":\"v208\",\"type\":\"u64\"},{\"name\":\"v209\",\"type\":\"u64\"},{\"name\":\"v210\",\"type\":\"u64\"},{\"name\":\"v211\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v204\",\"v205\",\"v206\",\"v207\",\"v208\",\"v209\",\"v210\",\"v211\",\"v214\",\"v215\"],\"op\":\"jump\",\"target\":\"b17\"}},{\"id\":\"b17\",\"ops\":[{\"args\":[\"v216\"],\"attrs\":{},\"op\":\"buffer.len\",\"out\":[{\"name\":\"v226\",\"type\":\"usize\"}]},{\"args\":[\"v226\"],\"attrs\":{\"mode\":\"wrap\"},\"op\":\"int.cast\",\"out\":[{\"name\":\"v227\",\"type\":\"u64\"}]},{\"args\":[\"v225\",\"v227\"],\"attrs\":{},\"op\":\"compare.lt\",\"out\":[{\"name\":\"v228\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v216\",\"type\":\"readbuf\"},{\"name\":\"v217\",\"type\":\"mutbuf\"},{\"name\":\"v218\",\"type\":\"u64\"},{\"name\":\"v219\",\"type\":\"u64\"},{\"name\":\"v220\",\"type\":\"u64\"},{\"name\":\"v221\",\"type\":\"u64\"},{\"name\":\"v222\",\"type\":\"u64\"},{\"name\":\"v223\",\"type\":\"u64\"},{\"name\":\"v224\",\"type\":\"u64\"},{\"name\":\"v225\",\"type\":\"u64\"}],\"term\":{\"cond\":\"v228\",\"else\":{\"args\":[\"v216\",\"v217\",\"v218\",\"v219\",\"v220\",\"v221\",\"v222\",\"v223\",\"v224\",\"v225\",\"v228\"],\"target\":\"b19\"},\"op\":\"branch\",\"then\":{\"args\":[\"v216\",\"v217\",\"v218\",\"v219\",\"v220\",\"v221\",\"v222\",\"v223\",\"v224\",\"v225\"],\"target\":\"b18\"}}},{\"id\":\"b18\",\"ops\":[{\"args\":[\"v238\"],\"attrs\":{\"mode\":\"wrap\"},\"op\":\"int.cast\",\"out\":[{\"name\":\"v251\",\"type\":\"usize\"}]},{\"args\":[\"v229\",\"v251\"],\"attrs\":{},\"op\":\"buffer.load\",\"out\":[{\"name\":\"v252\",\"type\":\"u8\"}]},{\"args\":[\"v252\"],\"attrs\":{\"mode\":\"wrap\"},\"op\":\"int.cast\",\"out\":[{\"name\":\"v253\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":10},\"op\":\"const\",\"out\":[{\"name\":\"v254\",\"type\":\"u64\"}]},{\"args\":[\"v253\",\"v254\"],\"attrs\":{},\"op\":\"compare.ne\",\"out\":[{\"name\":\"v255\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v229\",\"type\":\"readbuf\"},{\"name\":\"v230\",\"type\":\"mutbuf\"},{\"name\":\"v231\",\"type\":\"u64\"},{\"name\":\"v232\",\"type\":\"u64\"},{\"name\":\"v233\",\"type\":\"u64\"},{\"name\":\"v234\",\"type\":\"u64\"},{\"name\":\"v235\",\"type\":\"u64\"},{\"name\":\"v236\",\"type\":\"u64\"},{\"name\":\"v237\",\"type\":\"u64\"},{\"name\":\"v238\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v229\",\"v230\",\"v231\",\"v232\",\"v233\",\"v234\",\"v235\",\"v236\",\"v237\",\"v238\",\"v255\"],\"op\":\"jump\",\"target\":\"b19\"}},{\"id\":\"b19\",\"ops\":[],\"params\":[{\"name\":\"v240\",\"type\":\"readbuf\"},{\"name\":\"v241\",\"type\":\"mutbuf\"},{\"name\":\"v242\",\"type\":\"u64\"},{\"name\":\"v243\",\"type\":\"u64\"},{\"name\":\"v244\",\"type\":\"u64\"},{\"name\":\"v245\",\"type\":\"u64\"},{\"name\":\"v246\",\"type\":\"u64\"},{\"name\":\"v247\",\"type\":\"u64\"},{\"name\":\"v248\",\"type\":\"u64\"},{\"name\":\"v249\",\"type\":\"u64\"},{\"name\":\"v250\",\"type\":\"bool\"}],\"term\":{\"cond\":\"v250\",\"else\":{\"args\":[\"v240\",\"v241\",\"v242\",\"v243\",\"v244\",\"v245\",\"v246\",\"v247\",\"v248\",\"v249\"],\"target\":\"b21\"},\"op\":\"branch\",\"then\":{\"args\":[\"v240\",\"v241\",\"v242\",\"v243\",\"v244\",\"v245\",\"v246\",\"v247\",\"v248\",\"v249\"],\"target\":\"b20\"}}},{\"id\":\"b20\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":1},\"op\":\"const\",\"out\":[{\"name\":\"v276\",\"type\":\"u64\"}]},{\"args\":[\"v265\",\"v276\"],\"attrs\":{},\"op\":\"int.add.wrap\",\"out\":[{\"name\":\"v277\",\"type\":\"u64\"}]}],\"params\":[{\"name\":\"v256\",\"type\":\"readbuf\"},{\"name\":\"v257\",\"type\":\"mutbuf\"},{\"name\":\"v258\",\"type\":\"u64\"},{\"name\":\"v259\",\"type\":\"u64\"},{\"name\":\"v260\",\"type\":\"u64\"},{\"name\":\"v261\",\"type\":\"u64\"},{\"name\":\"v262\",\"type\":\"u64\"},{\"name\":\"v263\",\"type\":\"u64\"},{\"name\":\"v264\",\"type\":\"u64\"},{\"name\":\"v265\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v256\",\"v257\",\"v258\",\"v259\",\"v260\",\"v261\",\"v262\",\"v263\",\"v264\",\"v277\"],\"op\":\"jump\",\"target\":\"b17\"}},{\"id\":\"b21\",\"ops\":[{\"args\":[\"v266\"],\"attrs\":{},\"op\":\"buffer.len\",\"out\":[{\"name\":\"v278\",\"type\":\"usize\"}]},{\"args\":[\"v278\"],\"attrs\":{\"mode\":\"wrap\"},\"op\":\"int.cast\",\"out\":[{\"name\":\"v279\",\"type\":\"u64\"}]},{\"args\":[\"v275\",\"v279\"],\"attrs\":{},\"op\":\"compare.eq\",\"out\":[{\"name\":\"v280\",\"type\":\"bool\"}]}],\"params\":[{\"name\":\"v266\",\"type\":\"readbuf\"},{\"name\":\"v267\",\"type\":\"mutbuf\"},{\"name\":\"v268\",\"type\":\"u64\"},{\"name\":\"v269\",\"type\":\"u64\"},{\"name\":\"v270\",\"type\":\"u64\"},{\"name\":\"v271\",\"type\":\"u64\"},{\"name\":\"v272\",\"type\":\"u64\"},{\"name\":\"v273\",\"type\":\"u64\"},{\"name\":\"v274\",\"type\":\"u64\"},{\"name\":\"v275\",\"type\":\"u64\"}],\"term\":{\"cond\":\"v280\",\"else\":{\"args\":[\"v266\",\"v267\",\"v268\",\"v269\",\"v270\",\"v271\",\"v272\",\"v273\",\"v274\",\"v275\"],\"target\":\"b23\"},\"op\":\"branch\",\"then\":{\"args\":[\"v266\",\"v267\"],\"target\":\"b22\"}}},{\"id\":\"b22\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":46},\"op\":\"const\",\"out\":[{\"name\":\"v301\",\"type\":\"u64\"}]},{\"args\":[\"v282\",\"v301\"],\"attrs\":{\"function\":\"f35\"},\"op\":\"call\",\"out\":[{\"name\":\"v302\",\"type\":\"u64\"}]}],\"params\":[{\"name\":\"v281\",\"type\":\"readbuf\"},{\"name\":\"v282\",\"type\":\"mutbuf\"}],\"term\":{\"op\":\"ret\",\"values\":[\"v302\"]}},{\"id\":\"b23\",\"ops\":[{\"args\":[],\"attrs\":{\"value\":0},\"op\":\"const\",\"out\":[{\"name\":\"v303\",\"type\":\"u64\"}]},{\"args\":[],\"attrs\":{\"value\":1},\"op\":\"const\",\"out\":[{\"name\":\"v304\",\"type\":\"u64\"}]},{\"args\":[\"v300\",\"v304\"],\"attrs\":{},\"op\":\"int.add.wrap\",\"out\":[{\"name\":\"v305\",\"type\":\"u64\"}]},{\"args\":[\"v292\",\"v303\",\"v305\"],\"attrs\":{\"function\":\"f38\"},\"op\":\"call\",\"out\":[{\"name\":\"v306\",\"type\":\"u64\"}]},{\"args\":[\"v291\",\"v292\"],\"attrs\":{\"function\":\"f30\"},\"op\":\"call\",\"out\":[{\"name\":\"v307\",\"type\":\"u64\"}]}],\"params\":[{\"name\":\"v291\",\"type\":\"readbuf\"},{\"name\":\"v292\",\"type\":\"mutbuf\"},{\"name\":\"v293\",\"type\":\"u64\"},{\"name\":\"v294\",\"type\":\"u64\"},{\"name\":\"v295\",\"type\":\"u64\"},{\"name\":\"v296\",\"type\":\"u64\"},{\"name\":\"v297\",\"type\":\"u64\"},{\"name\":\"v298\",\"type\":\"u64\"},{\"name\":\"v299\",\"type\":\"u64\"},{\"name\":\"v300\",\"type\":\"u64\"}],\"term\":{\"args\":[\"v291\",\"v292\",\"v293\",\"v294\",\"v295\",\"v296\",\"v297\",\"v298\",\"v299\"],\"op\":\"jump\",\"target\":\"b1\"}}],\"effects\":[\"read\",\"write\",\"trap\"],\"entry\":\"b0\",\"name\":\"f119\",\"params\":[{\"name\":\"v0\",\"type\":\"readbuf\"},{\"name\":\"v1\",\"type\":\"mutbuf\"}],\"returns\":[\"u64\"]}\n"
PREVIOUS_DISCOVER = json.loads(PREVIOUS_DISCOVER_JSON)
REFERENCE_STEPS = 2_000_000
CAPACITY = 1 << 20
LINE_PROBE = r"""
def line_probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    start = word_load(s, 0)
    end = scan_line(s, start)
    put(o, 0, end)
    return 0
"""
DISCOVERY_PROBE = r"""
def discovery_probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    fill_range(o, 0, length(o), 0)
    next_token(s, o)
    discover_blocks(s, o)
    return 0
"""


def _probe(text, names, signatures, total_calls):
    node = ast.parse(text).body[0]
    names = {**names, node.name: node.name}
    signatures = {**signatures, node.name: (["readbuf", "mutbuf", "mutbuf"], "u32")}
    builder = generator.Builder(node, names, signatures, total_calls)
    builder.statements(node.body)
    return {"name": node.name, "params": [builder.param(v) for v in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks}


def programs():
    doc, names = generator.document()
    functions = {fn["name"]: fn for fn in doc["functions"]}
    nodes = ast.parse(generator.source_program()).body
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total_calls = generator.total_scalar_functions(nodes)
    assert sha256(PREVIOUS_DISCOVER_JSON.encode()).hexdigest() == "e1fdf789925bb60246a3814448438689163301506a02a7670c797937c0e5f695"
    assert PREVIOUS_DISCOVER["name"] == names["discover_blocks"] == "f119"
    result = {}
    for variant, text in (("line", LINE_PROBE), ("discovery-previous", DISCOVERY_PROBE),
                          ("discovery-candidate", DISCOVERY_PROBE)):
        probe = _probe(text, names, signatures, total_calls)
        replacements = {names["discover_blocks"]: PREVIOUS_DISCOVER} if variant == "discovery-previous" else {}
        needed = set()
        def visit(fn):
            for block in fn["blocks"]:
                for op in block["ops"]:
                    if op["op"] == "call":
                        name = op["attrs"]["function"]
                        if name not in needed:
                            needed.add(name)
                            visit(replacements.get(name, functions[name]))
        visit(probe)
        closure = [probe] + [replacements.get(fn["name"], fn) for fn in doc["functions"] if fn["name"] in needed]
        raw = render_assembly({"schema": "hepta.hia.program.v9", "module": "line_scan_controls",
                               "functions": closure}).encode()
        assemble_program(raw)
        result[variant] = raw
    return result


def line_cases():
    for byte in range(256):
        value = bytes([byte])
        yield ("byte-%03d" % byte, value, 8)
        yield ("prefix-%03d" % byte, b"abc" + value + b"\nend", 8)
        yield ("offset-%03d" % byte, b"\n" + value + b"x\n", 9)
    boundary = (
        (b"", 8), (b"", 0), (b"", 9), (b"", (1 << 64) - 1),
        (b"\n", 8), (b"\n", 9), (b"\n", 10),
        (b"abc", 8), (b"abc", 9), (b"abc", 11), (b"abc", 12),
        (b"a\nb\n", 8), (b"a\nb\n", 10), (b"a\nb\n", 12),
        (b"x" * 4096 + b"\n", 8), (b"x" * 65528 + b"\n", 65534),
        (b"x" * (CAPACITY - 9) + b"\n", CAPACITY - 4),
        (b"x" * (CAPACITY - 8), CAPACITY - 1),
    )
    for index, (payload, start) in enumerate(boundary):
        yield ("boundary-%02d" % index, payload, start)


def discovery_cases():
    fixed = (
        b"", b"b0)", b"b0)\n", b"b0)\nend", b"b0)\nend\n",
        b"b0)\nblock b0()\n  ret()\nend\n",
        b"entry_name)\nblock entry_name()\n  ret()\nend\n",
        b"b0)\nblock b0()\n", b"b0)\nblock b0()\n  ret()",
        b"b0)\nblock b0()\nblock b0()\nend\n",
        b"aaB)\nblock aaB()\nblock aba()\nend\n",
        b"b0)\nblock end()\nblock block()\nend\n",
        b"b0)\nblock _()\nend\n", b"b0)\nblock 7a()\nend\n",
        b'b0)\nblock "b0"()\nend\n', b"b0)\nblock \xff()\nend\n",
        b"b0)\nblock " + b"x" * 128 + b"()\nend\n",
        b"b0)\nblock " + b"x" * 129 + b"()\nend\n",
        b"b0)\nblock b0()\n" + b"\xff" * 1024 + b"\nend\n",
        b"b0)\nblock b0()\n" + b" " * 4096 + b"\nend\n",
        b"b0)\nblock b0()\r\nend\n",
        b"b0)\nend:u64 = const() {}\nend\n",
        b"b0)\nblock:u64 = const() {}\nend\n",
        b"b0)\n_ = const() {}\nend\n",
    )
    for index, wire in enumerate(fixed):
        yield ("discovery-%02d" % index, wire)
    for count in (1, 16, 128, 256, 257):
        wire = b"b0)\n" + b"".join(("block b%d()\n" % i).encode() for i in range(count)) + b"end\n"
        yield ("block-count-%03d" % count, wire)


def independent_reference():
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    sources = programs()
    checked = {key: assemble_program(raw) for key, raw in sources.items()}
    def call(variant, wire, capacity):
        program = checked[variant]
        entry = program.as_dict()["functions"][0]
        machine = _Machine(program, REFERENCE_STEPS, 16 << 20, None, 256)
        roots = [_Owner(-1, bytearray(wire)), _Owner(-2, bytearray(b"\xa5" * capacity)),
                 _Owner(-3, bytearray(CAPACITY))]
        args = [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)]
        returned = machine.invoke(entry, args)
        assert returned == [0], (variant, returned)
        assert bytes(roots[0].data) == wire
        assert not machine.owners and not machine.chains
        assert machine.loans_started == machine.loans_ended
        return bytes(roots[1].data)
    lines = []
    for case, payload, start in line_cases():
        wire = struct.pack("<Q", start) + payload
        index = wire.find(b"\n", start) if start < len(wire) else -1
        end = start if start >= len(wire) else (len(wire) if index < 0 else index)
        expected = struct.pack("<Q", end) + b"\xa5" * 24
        assert call("line", wire, 32) == expected, case
        lines.append({"id": case, "wire": wire, "expected": expected})
    discoveries = []
    for case, wire in discovery_cases():
        previous = call("discovery-previous", wire, CAPACITY)
        candidate = call("discovery-candidate", wire, CAPACITY)
        assert previous == candidate, case
        discoveries.append({"id": case, "wire": wire, "expected": previous})
    return sources, lines, discoveries


class SelfhostLineScanTests(unittest.TestCase):
    def test_generated_source_uses_one_helper_with_unchanged_caps(self):
        from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS
        doc, names = generator.document()
        self.assertEqual(render_assembly(doc).encode(),
                         (generator.ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes())
        self.assertEqual((MAX_FUNCTIONS, MAX_INSTRUCTIONS, MAX_BLOCKS), (128, 8192, 1536))
        self.assertEqual(len(doc["functions"]), 128)
        self.assertLessEqual(sum(len(fn["blocks"]) for fn in doc["functions"]), MAX_BLOCKS)
        self.assertLessEqual(sum(len(b["ops"]) for fn in doc["functions"] for b in fn["blocks"]), MAX_INSTRUCTIONS)
        self.assertIn("scan_line", names)
        self.assertEqual(len(list(line_cases())), 786)
        self.assertEqual(len(list(discovery_cases())), 29)

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower() in ("x86_64", "amd64")
                         and shutil.which("ld"), "Linux x86-64 native bootstrap required")
    def test_byte_boundary_discovery_and_fresh_native_fixed_point(self):
        from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke, SOURCE
        sources, lines, discoveries = independent_reference()
        self.assertEqual((len(lines), len(discoveries)), (786, 29))
        with tempfile.TemporaryDirectory(prefix="hia-line-scan-") as name:
            root = Path(name)
            reference = []
            for group, rows in (("line", lines), ("discovery", discoveries)):
                for row in rows:
                    folder = root / "reference" / group
                    folder.mkdir(parents=True, exist_ok=True)
                    (folder / (row["id"] + ".input.bin")).write_bytes(row["wire"])
                    (folder / (row["id"] + ".output.bin")).write_bytes(row["expected"])
                    reference.append({"group": group, "id": row["id"], "input_bytes": len(row["wire"]),
                        "input_sha256": sha256(row["wire"]).hexdigest(),
                        "output_bytes": len(row["expected"]), "output_sha256": sha256(row["expected"]).hexdigest()})
            (root / "independent-reference.json").write_text(json.dumps(
                {"before_B0": True, "reference_steps_per_call": REFERENCE_STEPS, "rows": reference},
                sort_keys=True, indent=2) + "\n")
            seed, seed_receipt = build_seed(root)
            (root / "B0.receipt.json").write_text(json.dumps(seed_receipt, sort_keys=True, indent=2) + "\n")
            b1, _ = compile_stage(root, "B1", seed, SOURCE.read_bytes(), image_format="seed-shared")
            b2, _ = compile_stage(root, "B2", b1, SOURCE.read_bytes())
            self.assertEqual(b1.read_bytes(), b2.read_bytes())
            images = {key: compile_stage(root, key, b2, raw)[0] for key, raw in sources.items()}
            count = 0
            for group, rows, variants, capacity in (
                ("line", lines, ("line",), 32),
                ("discovery", discoveries, ("discovery-previous", "discovery-candidate"), CAPACITY)):
                for index, row in enumerate(rows):
                    for variant in variants:
                        actual, output = invoke(root, "%s-%04d-%s" % (group, index, variant),
                                                images[variant], row["wire"], capacity=capacity,
                                                workspace_size=CAPACITY, workspace_fill=0)
                        self.assertEqual((actual["status"], actual["core_u32"]), ("returned", 0),
                                         (row["id"], variant, actual))
                        self.assertEqual(output, row["expected"], (row["id"], variant))
                        self.assertTrue(actual["source_unchanged"])
                        self.assertEqual(actual["forbidden_compiler_modules_loaded"], [])
                        self.assertEqual(actual["limits"]["cpu_seconds"], 10)
                        self.assertEqual(actual["limits"]["address_bytes"], 256 << 20)
                        self.assertEqual(actual["limits"]["stack_bytes"], 8 << 20)
                        self.assertFalse(actual["limits"]["core_dumpable"])
                        count += 1
            self.case_counts = {"line_cases": len(lines), "discovery_cases": len(discoveries),
                "native_calls": count, "independent_VM_calls": len(lines) + 2 * len(discoveries),
                "fresh_B0_B1_B2": True, "B1_B2_bytes": len(b2.read_bytes()),
                "B1_B2_sha256": sha256(b2.read_bytes()).hexdigest(), "all_inputs_proved": False}


if __name__ == "__main__":
    unittest.main()
