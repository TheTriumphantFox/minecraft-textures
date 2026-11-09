import com.google.gson.*; import com.mojang.serialization.*; import java.nio.file.*;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.metadata.pack.*;
import net.minecraft.server.packs.repository.PackCompatibility;
import net.minecraft.SharedConstants;
public class McmetaCheck {
  public static void main(String[] a) throws Exception {
    SharedConstants.tryDetectVersion();
    net.minecraft.server.Bootstrap.bootStrap();
    PackFormat cur = SharedConstants.getCurrentVersion().packVersion(PackType.CLIENT_RESOURCES);
    JsonObject root = JsonParser.parseString(Files.readString(Path.of(a[0]))).getAsJsonObject();
    System.out.println("game=" + SharedConstants.getCurrentVersion().name() + " format=" + cur);
    var r = PackMetadataSection.CLIENT_TYPE.codec().parse(JsonOps.INSTANCE, root.get("pack"));
    if (r.isError()) { System.out.println("STRICT: ERROR " + r.error().get().message());
      var f = PackMetadataSection.FALLBACK_TYPE.codec().parse(JsonOps.INSTANCE, root.get("pack"));
      if (f.isSuccess()) System.out.println("FALLBACK compat=" + PackCompatibility.forVersion(f.getOrThrow().supportedFormats(), cur));
      System.exit(1); }
    var m = r.getOrThrow();
    var c = PackCompatibility.forVersion(m.supportedFormats(), cur);
    System.out.println("STRICT: OK range=" + m.supportedFormats() + " compat=" + c);
    System.exit(c == PackCompatibility.COMPATIBLE ? 0 : 1);
  }
}
