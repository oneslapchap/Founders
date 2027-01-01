The offline viewer embeds the Three.js r180 subset in `three.js` with its MIT notice. No runtime network, package manager or build step is required.

To rebuild from this directory in a temporary workspace with npm, copy the files back after running the following commands.

```sh
npm install three@0.180.0 esbuild@0.28.2
echo "export {WebGLRenderer,Scene,Color,HemisphereLight,DirectionalLight,OrthographicCamera,Vector3,BoxGeometry,CylinderGeometry,SphereGeometry,ConeGeometry,DodecahedronGeometry,InstancedMesh,MeshStandardMaterial,MeshLambertMaterial,MeshBasicMaterial,Matrix4,Object3D,Shape,ExtrudeGeometry,Mesh,PCFSoftShadowMap,DoubleSide} from 'three';" > export.js
npx esbuild export.js --bundle --minify --format=iife --global-name=THREE --outfile=three.min.js
cp node_modules/three/LICENSE three.LICENSE
( echo '/* three.js r180'; cat three.LICENSE; echo '*/'; cat three.min.js ) > three.js
```
