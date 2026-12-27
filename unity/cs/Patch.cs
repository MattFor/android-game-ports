// patch refs MANAGED OUT            copies of the game's libraries where everything is public: our C# is compiled against them
// patch apply MANAGED PORT.dll      puts our methods into the game's libraries, as their attributes say, and PORT.dll beside them
// Each row of the old tables keeps its number, and new rows come after them. So a recipe can describe the result without the code of the game.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using dnlib.DotNet;
using dnlib.DotNet.Emit;
using dnlib.DotNet.Writer;

static class Patch
{
    static readonly HashSet<string> Engine = new() { "mscorlib", "System", "System.Core", "System.Xml", "System.Configuration", "UnityEngine", "Port" };
    static readonly HashSet<ModuleDef> Changed = new();

    /// A class of the library that gets the call is that class itself. The importer alone names it as part of a module "Port.dll".
    sealed class Home : ImportMapper
    {
        readonly ModuleDef module;
        public Home(ModuleDef module) { this.module = module; }
        public override ITypeDefOrRef Map(ITypeDefOrRef source) => source is not TypeSpec && source.ResolveTypeDef() is { } type && type.Module == module ? type : null;
    }

    static int Main(string[] args)
    {
        var context = new ModuleContext();
        var resolver = new AssemblyResolver(context) { UseGAC = false, EnableTypeDefCache = true };
        context.AssemblyResolver = resolver;
        context.Resolver = new Resolver(resolver);
        var game = Directory.GetFiles(args[1], "*.dll").OrderBy(f => f, StringComparer.Ordinal).Select(f => ModuleDefMD.Load(File.ReadAllBytes(f), context)).ToList();
        game.ForEach(m => resolver.AddToCache(m));
        if (args[0] == "refs")
        {
            Directory.CreateDirectory(args[2]);
            foreach (var m in game)
            {
                if (!Engine.Contains(m.Assembly.Name)) Publish(m);
                m.Write(Path.Combine(args[2], m.Assembly.Name + ".dll"));
            }
            return 0;
        }
        var port = ModuleDefMD.Load(File.ReadAllBytes(args[2]), context);
        resolver.AddToCache(port);
        Apply(game.Where(m => !Engine.Contains(m.Assembly.Name)).ToList(), port);
        foreach (var m in game.Where(Changed.Contains))
        {
            var options = new ModuleWriterOptions(m);
            options.MetadataOptions.Flags |= MetadataFlags.PreserveAll;
            var path = Path.Combine(args[1], m.Assembly.Name + ".dll");
            m.Write(path, options);
            if (ModuleDefMD.Load(File.ReadAllBytes(path)).GetTypeRefs().FirstOrDefault(r => r.ResolutionScope is not (AssemblyRef or TypeRef)) is { } lost)
                throw Stop($"{m.Assembly.Name}: the old Mono would not find {lost.FullName} in {lost.ResolutionScope}");
        }
        port.Write(Path.Combine(args[1], "Port.dll"));
        return 0;
    }

    static void Publish(ModuleDef module)
    {
        foreach (var type in module.GetTypes())
        {
            if (type.Name.Contains("<")) continue;
            Open(type);
            var events = type.Events.Select(e => e.Name).ToHashSet();
            foreach (var m in type.Methods) if (!m.IsStatic || !m.IsConstructor) m.Access = MethodAttributes.Public;
            foreach (var f in type.Fields) if (!f.IsPublic && !events.Contains(f.Name) && !f.Name.Contains("<")) f.Access = FieldAttributes.Public;
        }
    }

    static void Open(TypeDef type)
    {
        type.Visibility = type.IsNested ? TypeAttributes.NestedPublic : TypeAttributes.Public;
        Changed.Add(type.Module);
    }

    static Exception Stop(string why) => new InvalidOperationException(why);

    static TypeDef Named(CustomAttribute mark) => ((TypeSig)mark.ConstructorArguments[0].Value).ToTypeDefOrRef().ResolveTypeDefThrow();

    static void Apply(List<ModuleDefMD> game, ModuleDefMD port)
    {
        foreach (var method in game.SelectMany(m => m.GetTypes()).SelectMany(t => t.Methods).Where(m => m.HasBody)) method.Body.KeepOldMaxStack = true;
        foreach (var mark in port.Assembly.CustomAttributes.Where(a => a.AttributeType.Name == "Silent").ToList())
        {
            foreach (var m in Named(mark).Methods.Where(m => m.HasBody && !(m.IsConstructor && !m.IsStatic))) Empty(m);
            port.Assembly.CustomAttributes.Remove(mark);
        }
        var old = new List<(MethodDef hook, MethodDef target, MethodDef was)>();  // our method, the game's method and its old code
        var calls = new Dictionary<string, MethodDef>();    // full name of a method -> ours, in every call of the game
        foreach (var hook in port.GetTypes().SelectMany(t => t.Methods).Where(m => m.HasCustomAttributes).ToList())
        {
            foreach (var mark in hook.CustomAttributes.Where(a => a.AttributeType.Name == "Replace" || a.AttributeType.Name == "Instead").ToList())
            {
                var target = Find(Named(mark), (UTF8String)mark.ConstructorArguments[1].Value, hook);
                if (mark.AttributeType.Name == "Instead") calls.Add(target.FullName, hook);
                else old.Add((hook, target, Replace(target, hook)));
                hook.CustomAttributes.Remove(mark);
            }
        }
        foreach (var method in game.Append(port).SelectMany(m => m.GetTypes()).SelectMany(t => t.Methods).Where(m => m.HasBody).ToList())
        {
            var ours = method.Module == port;
            var mine = old.Where(o => o.hook == method).ToList();
            foreach (var step in method.Body.Instructions)
            {
                if (step.Operand is not IMethod { IsMethod: true } to || to is MethodSpec) continue;
                var was = ours ? mine.FirstOrDefault(o => Same(to, o.target)).was : null;
                if (was != null) Call(step, method, was);
                else if (!ours && calls.TryGetValue(to.FullName, out var hook) && step.OpCode.FlowControl == FlowControl.Call) Call(step, method, hook);
            }
        }
        foreach (var method in port.GetTypes().SelectMany(t => t.Methods).Where(m => m.HasBody))
            foreach (var step in method.Body.Instructions) Reach(step.Operand);
        foreach (var type in port.GetTypes()) if (type.BaseType != null) Reach(type.BaseType);
    }

    static void Call(Instruction step, MethodDef from, MethodDef to)
    {
        step.Operand = new Importer(from.Module, ImporterOptions.TryToUseDefs, new GenericParamContext(), new Home(from.Module)).Import(to);
        step.OpCode = OpCodes.Call;
        Changed.Add(from.Module);
    }

    static void Empty(MethodDef method)
    {
        method.Body = new CilBody { InitLocals = true };
        if (method.ReturnType.ElementType != ElementType.Void)
        {
            method.Body.Variables.Add(new Local(method.ReturnType));
            method.Body.Instructions.Add(OpCodes.Ldloc_0.ToInstruction());
        }
        method.Body.Instructions.Add(OpCodes.Ret.ToInstruction());
        Changed.Add(method.Module);
    }

    /// Is this call, in our method, meant for the game's method? The compiler names the class that declared a virtual method first.
    static bool Same(IMethod to, MethodDef target)
    {
        if (to.Name != target.Name || !to.MethodSig.Params.Select(p => p.FullName).SequenceEqual(target.MethodSig.Params.Select(p => p.FullName))) return false;
        for (var t = target.DeclaringType; t != null; t = t.BaseType?.ResolveTypeDef()) if (t.FullName == to.DeclaringType.FullName) return true;
        return false;
    }

    /// The game's method, by name and by the parameters of ours (ours is static: an object comes first).
    static MethodDef Find(TypeDef type, string name, MethodDef hook)
    {
        var want = hook.MethodSig.Params.Select(p => p.FullName).ToList();
        var found = type.Methods.Where(m => m.Name == name &&
            (m.IsStatic ? want : want.Skip(1)).SequenceEqual(m.MethodSig.Params.Select(p => p.FullName)) &&
            (m.IsStatic || want.FirstOrDefault() == type.FullName) && m.ReturnType.FullName == hook.ReturnType.FullName).ToList();
        if (found.Count != 1) throw Stop($"{hook.FullName}: {found.Count} methods {type.FullName}.{name} with these parameters");
        if (!hook.IsStatic || !hook.IsPublic || !hook.DeclaringType.IsPublic) throw Stop($"{hook.FullName}: must be public and static");
        return found[0];
    }

    /// The old code moves to a static method NAME_was, the old method calls ours. NAME_was is in a class of its own, at the end of the tables. The class
    /// is inside the old one, because only so may its code use the private members.
    static MethodDef Replace(MethodDef target, MethodDef hook)
    {
        var type = target.DeclaringType;
        if (!target.HasBody) throw Stop($"{target.FullName}: no code to replace");
        if (type.HasGenericParameters || type.IsValueType) throw Stop($"{type.FullName}: has type parameters, or is no class");
        var home = type.NestedTypes.FirstOrDefault(t => t.Name == "Was");
        if (home == null)
            type.NestedTypes.Add(home = new TypeDefUser("", "Was", type.Module.CorLibTypes.Object.TypeDefOrRef)
                { Attributes = TypeAttributes.NestedPublic | TypeAttributes.Abstract | TypeAttributes.Sealed });
        var was = new MethodDefUser(target.Name.String.Trim('.') + "_was", MethodSig.CreateStatic(target.ReturnType, target.Parameters.Select(p => p.Type).ToArray()),
            MethodAttributes.Public | MethodAttributes.HideBySig | MethodAttributes.Static);
        home.Methods.Add(was);
        was.Body = target.Body;
        foreach (var step in was.Body.Instructions) if (step.Operand is Parameter p) step.Operand = was.Parameters[p.Index];
        target.Body = new CilBody();
        foreach (var p in target.Parameters) target.Body.Instructions.Add(OpCodes.Ldarg.ToInstruction(p));
        var call = OpCodes.Call.ToInstruction(hook);
        Call(call, target, hook);
        target.Body.Instructions.Add(call);
        target.Body.Instructions.Add(OpCodes.Ret.ToInstruction());
        target.Body.OptimizeMacros();
        return was;
    }

    /// Old Mono refuses private members of another library. Unity saves public fields in its scenes, so an opened field is marked not to be saved.
    static void Reach(object operand)
    {
        if (operand is MethodSpec spec)
        {
            foreach (var a in spec.GenericInstMethodSig.GenericArguments) Reach(a.ToTypeDefOrRef());
            Reach(spec.Method);
        }
        else if (operand is IMethod { IsMethod: true } m)
        {
            Reach(m.DeclaringType);
            var d = m.ResolveMethodDef();
            if (d == null) { if (m.DeclaringType.ToTypeSig().IsSingleOrMultiDimensionalArray) return; throw Stop($"{m.FullName}: not found"); }
            if (Engine.Contains(d.Module.Assembly.Name) || d.IsPublic) return;
            if (d.IsVirtual) throw Stop($"{d.FullName}: virtual and not public");
            d.Access = MethodAttributes.Public;
            Changed.Add(d.Module);
        }
        else if (operand is IField { IsField: true } f)
        {
            Reach(f.DeclaringType);
            var d = f.ResolveFieldDef() ?? throw Stop($"{f.FullName}: not found");
            if (Engine.Contains(d.Module.Assembly.Name) || d.IsPublic) return;
            d.Access = FieldAttributes.Public;
            if (!d.IsStatic && !d.CustomAttributes.Any(a => a.AttributeType.Name == "SerializeField")) d.IsNotSerialized = true;
            Changed.Add(d.Module);
        }
        else if (operand is ITypeDefOrRef t)
        {
            if (t.ToTypeSig() is GenericInstSig g) foreach (var a in g.GenericArguments) Reach(a.ToTypeDefOrRef());
            for (var d = t.ScopeType?.ResolveTypeDef(); d != null; d = d.DeclaringType)
                if (!Engine.Contains(d.Module.Assembly.Name) && !(d.IsPublic || d.IsNestedPublic)) Open(d);
        }
    }
}
