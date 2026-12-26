package port.patcher;

import android.security.keystore.*;

import com.android.apksig.ApkSigner;

import java.io.*;
import java.math.BigInteger;
import java.security.*;
import java.security.cert.X509Certificate;
import java.security.spec.ECGenParameterSpec;
import java.util.*;
import javax.security.auth.x500.X500Principal;

/** The signing key of this phone. Android makes it and keeps it, and nobody can read it, this app neither. */
final class Key {
    private static final String NAME = "port";

    private Key() {
    }

    private static KeyStore store() throws GeneralSecurityException, IOException {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        return store;
    }

    /** Null as long as nothing was signed. */
    static X509Certificate certificate() throws GeneralSecurityException, IOException {
        return (X509Certificate) store().getCertificate(NAME);
    }

    static void sign(File from, File to) throws GeneralSecurityException, IOException {
        if (certificate() == null) {
            KeyPairGenerator maker = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC, "AndroidKeyStore");
            maker.initialize(new KeyGenParameterSpec.Builder(NAME, KeyProperties.PURPOSE_SIGN).setDigests(KeyProperties.DIGEST_SHA256)
                    .setAlgorithmParameterSpec(new ECGenParameterSpec("secp256r1")).setCertificateSubject(new X500Principal("CN=" + NAME))
                    .setCertificateSerialNumber(BigInteger.ONE).setCertificateNotAfter(new GregorianCalendar(2100, Calendar.JANUARY, 1).getTime()).build());
            maker.generateKeyPair();
        }
        PrivateKey key = (PrivateKey) store().getKey(NAME, null);
        ApkSigner.SignerConfig signer = new ApkSigner.SignerConfig.Builder(NAME, key, Collections.singletonList(certificate())).build();
        try {
            new ApkSigner.Builder(Collections.singletonList(signer)).setInputApk(from).setOutputApk(to).setAlignmentPreserved(true)
                    .setV1SigningEnabled(false).setV4SigningEnabled(false).build().sign();
        } catch (com.android.apksig.apk.ApkFormatException e) {
            throw new IOException(e);
        }
    }
}
